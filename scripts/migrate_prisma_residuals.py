
#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_FILE = ROOT / "1.txt"

changes: dict[Path, str] = {}
originals: dict[Path, bytes] = {}
log_lines: list[str] = []


def log(message: str) -> None:
    print(message)
    log_lines.append(message)


def replace(
    path: str,
    old: str,
    new: str,
    description: str,
) -> None:
    file_path = ROOT / path

    if file_path not in changes:
        if not file_path.is_file():
            log(f"SKIP missing: {path}")
            return

        original = file_path.read_bytes()
        originals[file_path] = original
        try:
            changes[file_path] = original.decode("utf-8")
        except UnicodeDecodeError:
            log(f"SKIP non-UTF8: {path}")
            originals.pop(file_path, None)
            return

    content = changes[file_path]

    if old not in content:
        if new in content:
            log(f"SKIP already migrated: {description}")
        else:
            log(f"SKIP source differs: {description}")
        return

    count = content.count(old)
    changes[file_path] = content.replace(old, new)
    log(f"PATCH {path}: {description} ({count})")


def atomic_write(path: Path, content: bytes) -> None:
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    temp_path = Path(temp_name)

    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())

        os.chmod(temp_path, path.stat().st_mode)
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def apply() -> None:
    log("===== Kumo docs Prisma residual migration =====")
    log(f"Repository: {ROOT}")
    log("")

    # 1. Generic navigation documentation.
    replace(
        "src/components/layout/link-item.tsx",
        "`/`, `/prisma-orm/*`, `/prisma-postgres/*`",
        "`/`, `/orm/*`, `/postgres/*`",
        "Update activePaths examples",
    )

    # 2. Internal graph node IDs in the Agent Enrollment scene.
    # Exact quoted tokens are used here; prisma.config.ts and CLI commands
    # are intentionally not modified.
    replace(
        "src/components/concept-animation/flow-presets.ts",
        '"prisma"',
        '"kumo"',
        "Rename Agent Enrollment graph node ID",
    )

    # The old Prisma Cloud Action is not a Kumo Builds integration.
    replace(
        "src/components/concept-animation/flow-presets.ts",
        "a prisma/cloud-deploy-action workflow is an option for custom build steps.",
        "a custom GitHub Actions workflow is an option for custom build steps.",
        "Remove obsolete Prisma Cloud Action reference",
    )

    replace(
        "src/components/concept-animation/presets.ts",
        "a prisma/cloud-deploy-action workflow is an option for custom build steps.",
        "a custom GitHub Actions workflow is an option for custom build steps.",
        "Remove obsolete Prisma Cloud Action reference",
    )

    # 3. MCP discovery identity.
    replace(
        "src/lib/mcp-discovery.ts",
        'name: "prisma"',
        'name: "Kumo"',
        "Rename discovered MCP server",
    )

    # 4. The skill served by this Kumo documentation site.
    replace(
        "src/lib/agent-skill.ts",
        "name: prisma\n",
        "name: kumo\n",
        "Rename Kumo agent skill metadata",
    )

    # 5. These are test fixtures, not actual remote repository settings.
    test_path = "src/lib/last-modified.test.ts"

    replacements = [
        (
            'VERCEL_GIT_REPO_OWNER: "prisma"',
            'VERCEL_GIT_REPO_OWNER: "example-org"',
            "Vercel owner fixture",
        ),
        (
            'VERCEL_GIT_REPO_SLUG: "web"',
            'VERCEL_GIT_REPO_SLUG: "docs-site"',
            "Vercel repository fixture",
        ),
        (
            'GITHUB_REPOSITORY: "prisma/web"',
            'GITHUB_REPOSITORY: "example-org/docs-site"',
            "GitHub Actions repository fixture",
        ),
        (
            "https://github.com/prisma/web.git",
            "https://github.com/example-org/docs-site.git",
            "GitHub remote fixture",
        ),
        (
            "https://github.com/prisma/web\\n",
            "https://github.com/example-org/docs-site\\n",
            "HTTPS origin fixture",
        ),
        (
            "git@github.com:prisma/web.git",
            "git@github.com:example-org/docs-site.git",
            "SSH origin fixture",
        ),
        (
            "github.com/prisma/web.git/",
            "github.com/example-org/docs-site.git/",
            "Git error URL fixture",
        ),
    ]

    for old, new, description in replacements:
        replace(test_path, old, new, description)

    log("")
    log("===== Preflight complete =====")

    pending = {
        path: content.encode("utf-8")
        for path, content in changes.items()
        if content.encode("utf-8") != originals[path]
    }

    if not pending:
        log("No files need modification.")
        return

    written: list[Path] = []

    try:
        for path, content in pending.items():
            atomic_write(path, content)
            written.append(path)
            log(f"WRITE {path.relative_to(ROOT)}")

    except Exception as error:
        log(f"ERROR: {error}")
        log("Rolling back modified files...")

        rollback_errors = []

        for path in reversed(written):
            try:
                atomic_write(path, originals[path])
                log(f"ROLLBACK {path.relative_to(ROOT)}")
            except Exception as rollback_error:
                rollback_errors.append((path, rollback_error))
                log(f"ROLLBACK FAILED {path}: {rollback_error}")

        if rollback_errors:
            log("WARNING: Some files require manual recovery.")

        raise

    log("")
    log(f"Migration complete: {len(written)} files modified.")


if __name__ == "__main__":
    try:
        apply()
    except Exception as error:
        log(f"FAILED: {error}")
        sys.exit(1)
    finally:
        LOG_FILE.write_text(
            "\n".join(log_lines) + "\n",
            encoding="utf-8",
        )
