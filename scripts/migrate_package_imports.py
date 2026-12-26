
#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

PACKAGE_REPLACEMENTS = (
    ("@prisma-docs/ui", "@kumo-group/docs-ui"),
    ("@prisma/eclipse", "@kumo-group/eclipse"),
)

EXCLUDED_PARTS = {
    ".git",
    "node_modules",
    ".next",
    ".turbo",
    "dist",
    "build",
}

EXCLUDED_FILES = {
    "pnpm-lock.yaml",
    "next.config.mjs.bak",
    "scripts/migrate_package_imports.py",
}


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return [
        ROOT / item.decode()
        for item in result.stdout.split(b"\0")
        if item
    ]


def should_skip(path: Path) -> bool:
    relative = path.relative_to(ROOT).as_posix()

    if relative in EXCLUDED_FILES or path.name.endswith(".bak"):
        return True

    return any(part in EXCLUDED_PARTS for part in path.parts)


def migrate_text(path: Path) -> bool:
    try:
        original = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return False

    if "\0" in original:
        return False

    updated = original

    for old, new in PACKAGE_REPLACEMENTS:
        updated = updated.replace(old, new)

    # Next.js localFont paths: resolve font files through the npm package export.
    updated = re.sub(
        r"""src:\s*(['"])(?:\.\./)+packages/eclipse/src/static/fonts/([^'"]+)\1""",
        lambda match: (
            'src: require.resolve("@kumo-group/eclipse/fonts/'
            + match.group(2)
            + '")'
        ),
        updated,
    )

    # Remove obsolete TypeScript workspace aliases.
    if path.name == "tsconfig.json":
        updated = re.sub(
            r'^[ \t]*"@kumo-group/docs-ui/(?:components|lib|data)/\*"[ \t]*:.*(?:\r?\n|$)',
            "",
            updated,
            flags=re.MULTILINE,
        )

    if updated == original:
        return False

    path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    if not (ROOT / ".git").exists():
        print("ERROR: repository root not found")
        return 1

    changed: list[str] = []

    for path in tracked_files():
        if should_skip(path) or not path.is_file():
            continue

        if migrate_text(path):
            changed.append(path.relative_to(ROOT).as_posix())

    # PostCSS config is now provided by the published Eclipse package.
    postcss = ROOT / "postcss.config.mjs"
    if postcss.exists():
        content = postcss.read_text(encoding="utf-8")
        if "@kumo-group/docs-ui/postcss.config" in content:
            postcss.write_text(
                'export { default } from "@kumo-group/eclipse/postcss.config";\n',
                encoding="utf-8",
            )
            relative = postcss.relative_to(ROOT).as_posix()
            if relative not in changed:
                changed.append(relative)

    lines = [
        "Package migration",
        f"Changed files: {len(changed)}",
        "",
        *changed,
        "",
    ]
    LOG.write_text("\n".join(lines), encoding="utf-8")

    print(f"Changed files: {len(changed)}")
    for item in changed:
        print(f"  {item}")

    print(f"\nLog: {LOG}")
    print("\nExcluded: pnpm-lock.yaml (regenerate with pnpm install)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
