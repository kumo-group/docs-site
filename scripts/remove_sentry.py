from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
PACKAGE = ROOT / "package.json"
LOCK = ROOT / "pnpm-lock.yaml"
NEXT_CONFIG = ROOT / "next.config.mjs"

DELETE_FILES = [
    ROOT / "sentry.edge.config.ts",
    ROOT / "sentry.server.config.ts",
    ROOT / "src/instrumentation-client.ts",
    ROOT / "src/instrumentation.ts",
]

def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def main():
    if not PACKAGE.exists() or not NEXT_CONFIG.exists():
        sys.exit("ERROR: required project files are missing")

    package_data = json.loads(PACKAGE.read_text(encoding="utf-8"))
    next_content = NEXT_CONFIG.read_text(encoding="utf-8")

    dependencies = package_data.get("dependencies", {})
    dev_dependencies = package_data.get("devDependencies", {})

    has_dependency = (
        "@sentry/nextjs" in dependencies
        or "@sentry/nextjs" in dev_dependencies
    )
    has_import = 'import { withSentryConfig } from "@sentry/nextjs/config";' in next_content
    has_wrapper = "export default withSentryConfig(withMDX(config)," in next_content

    if has_import != has_wrapper:
        sys.exit("ERROR: inconsistent Sentry configuration; refusing modification")

    if has_wrapper:
        old_export = """export default withSentryConfig(withMDX(config), {
  org: "prisma-ch",
  project: "javascript-nextjs",
  authToken: process.env.SENTRY_AUTH_TOKEN,
  tunnelRoute: "/monitoring",
  silent: !process.env.CI,
  widenClientFileUpload: true,
  webpack: {
    automaticVercelMonitors: true,
    treeshake: {
      removeDebugLogging: true,
    },
  },
});"""
        if old_export not in next_content:
            sys.exit("ERROR: unexpected Sentry wrapper; refusing modification")
        next_content = next_content.replace(
            'import { withSentryConfig } from "@sentry/nextjs/config";\n', ""
        )
        next_content = next_content.replace(
            old_export, "export default withMDX(config);"
        )

    package_data["dependencies"].pop("@sentry/nextjs", None)
    package_data.get("devDependencies", {}).pop("@sentry/nextjs", None)

    package_updated = json.dumps(
        package_data, ensure_ascii=False, indent=2
    ) + "\n"
    json.loads(package_updated)

    targets = [PACKAGE, NEXT_CONFIG, LOCK, *DELETE_FILES]
    existing = [p for p in targets if p.exists()]

    with tempfile.TemporaryDirectory(prefix="remove-sentry-") as temp:
        backup = Path(temp)
        for path in existing:
            backup_path = backup / str(path.relative_to(ROOT))
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup_path)

        try:
            PACKAGE.write_text(package_updated, encoding="utf-8")
            NEXT_CONFIG.write_text(next_content, encoding="utf-8")

            for path in DELETE_FILES:
                if path.exists():
                    path.unlink()
                    log(f"REMOVED {path.relative_to(ROOT)}")

            if has_dependency:
                log("Running pnpm install --lockfile-only")
                subprocess.run(
                    ["pnpm", "install", "--lockfile-only"],
                    cwd=ROOT,
                    check=True,
                )

            log("Sentry removal completed")
        except Exception as exc:
            log(f"ERROR: {exc}; restoring backup")
            for path in existing:
                saved = backup / str(path.relative_to(ROOT))
                if saved.exists():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(saved, path)

            for path in DELETE_FILES:
                if path.exists() and path not in existing:
                    path.unlink()

            log("ROLLBACK completed")
            raise

if __name__ == "__main__":
    main()