#!/usr/bin/env python3
"""
Remove the lint-versions tool chain (Prisma npm version machinery).

The chain exists entirely for the fictional Prisma-renamed product set that
batch 1 removed: TRACKED_PACKAGES (prisma, @prisma/orm-postgres,
@prisma/orm-mongo, @prisma/prisma7), PACKAGES_PINNED_BY_PRISMA
(@prisma/cli-engine), and VERSIONED_TREES ((index)/v7, cli/v7, guides/v7,
orm/v6, orm/v7) which do not exist in content/docs. The current content
(Shark/Turalyon/Melon, installed via `go get`) contains zero npm pins, so the
tool can only ever no-op. User confirmed full-chain deletion (2026-12-27).

Removal list (5 actions):
  1. Delete src/lib/lint-versions.test.ts
  2. Delete scripts/version-utils.ts
  3. Delete scripts/lint-versions.ts
  4. package.json: drop the lint:versions / lint:versions:fix script lines
  5. README.md: drop the lint:versions table row

Deliberately NOT touched: scripts/generate-error-reference.mjs still emits a
`lint-versions-ignore-file` marker comment. The marker becomes inert once the
linter is gone; the generator itself belongs to batch 3.

Safety contract: preflight before any change (fail => no modifications),
backups, atomic edits, post-change residue scan, rollback on any failure,
log to 1.txt (write-only).

Run from the repository root:
  python3 scripts/migrate_kumo_remove_lint_versions.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = REPO_ROOT / "1.txt"
BACKUP_ROOT = REPO_ROOT / ".migration-backups"

TEST_FILE = REPO_ROOT / "src" / "lib" / "lint-versions.test.ts"
VERSION_UTILS = REPO_ROOT / "scripts" / "version-utils.ts"
LINT_VERSIONS_SCRIPT = REPO_ROOT / "scripts" / "lint-versions.ts"
PACKAGE_JSON = REPO_ROOT / "package.json"
README = REPO_ROOT / "README.md"

DELETE_FILES = [TEST_FILE, VERSION_UTILS, LINT_VERSIONS_SCRIPT]

PACKAGE_JSON_LINES = [
    '    "lint:versions": "tsx ./scripts/lint-versions.ts",\n',
    '    "lint:versions:fix": "tsx ./scripts/lint-versions.ts --fix",\n',
]

README_LINE = "| `pnpm lint:versions` | Check versioned documentation |\n"


def log(message: str) -> None:
    """Append a log line to 1.txt (write-only; never read back)."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def preflight() -> tuple[list[str], bool]:
    """Run all pre-change checks. Returns (failures, already_done)."""
    failures: list[str] = []

    # Idempotence: all three targets already gone => no-op success.
    if all(not path.exists() for path in DELETE_FILES):
        return [], True

    # Targets must exist and be readable.
    for target in DELETE_FILES:
        if not target.is_file():
            failures.append(f"missing deletion target: {target.relative_to(REPO_ROOT)}")
        elif not os.access(target, os.R_OK):
            failures.append(f"unreadable deletion target: {target.relative_to(REPO_ROOT)}")
    if failures:
        return failures, False

    # package.json: both script lines present exactly once; stays valid JSON
    # with the lines removed.
    pkg_text = PACKAGE_JSON.read_text(encoding="utf-8")
    for line in PACKAGE_JSON_LINES:
        if pkg_text.count(line) != 1:
            failures.append(f"package.json: expected exactly one of {line.strip()!r}")
    try:
        data = json.loads(pkg_text)
        for key in ("lint:versions", "lint:versions:fix"):
            if key not in data.get("scripts", {}):
                failures.append(f"package.json: scripts.{key} missing")
        stripped = json.loads(
            pkg_text.replace(PACKAGE_JSON_LINES[0], "").replace(PACKAGE_JSON_LINES[1], "")
        )
        for key in ("lint:versions", "lint:versions:fix"):
            if key in stripped.get("scripts", {}):
                failures.append(f"package.json: scripts.{key} still present after removal")
    except json.JSONDecodeError as error:
        failures.append(f"package.json: invalid JSON: {error}")

    # README: the table row present exactly once.
    readme_text = README.read_text(encoding="utf-8")
    if readme_text.count(README_LINE) != 1:
        failures.append(f"README.md: expected exactly one of {README_LINE.strip()!r}")

    # Nothing else in the tracked tree may reference the removed files or
    # their exports (excluding the log, backups, and this script).
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if (
            rel.startswith(".migration-backups/")
            or rel == "1.txt"
            or rel == "scripts/migrate_kumo_remove_lint_versions.py"
            or rel.startswith(".git/")
            or rel.startswith("node_modules/")
            or rel.startswith(".next/")
        ):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        # The deletion targets themselves naturally contain these names, and
        # tsconfig.tsbuildinfo is a git-ignored incremental build cache that
        # merely lists file names compiled in a previous run; neither counts
        # as a live reference.
        if path in DELETE_FILES or rel == "tsconfig.tsbuildinfo":
            continue
        for needle in ("version-utils", "lint-versions.ts", "lint:versions"):
            if needle in text and rel not in ("package.json", "README.md"):
                failures.append(f"{rel}: unexpected reference to {needle!r}")

    return failures, False


def atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(path.name + ".tmp-migration")
    with open(tmp_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def residue_scan() -> list[str]:
    """Post-change scan: the deleted chain must leave no references behind."""
    problems: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if (
            rel.startswith(".migration-backups/")
            or rel == "1.txt"
            or rel == "scripts/migrate_kumo_remove_lint_versions.py"
            or rel.startswith(".git/")
            or rel.startswith("node_modules/")
            or rel.startswith(".next/")
        ):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        # Same exclusions as the preflight scan: build cache and (already
        # deleted) target files carry the names without being references.
        if rel == "tsconfig.tsbuildinfo":
            continue
        for needle in ("version-utils", "lint-versions", "lint:versions"):
            if needle in text:
                # generate-error-reference.mjs keeps an inert marker comment
                # until batch 3 reworks the generator; it is the only allowed
                # remainder.
                if rel == "scripts/generate-error-reference.mjs" and needle != "lint:versions":
                    continue
                problems.append(f"{rel}: residue {needle!r}")
    return problems


def main() -> int:
    log("batch1b lint-versions chain removal: starting")
    print("[preflight] running pre-change checks ...")

    failures, already_done = preflight()
    if already_done:
        log("lint-versions removal: targets already gone; no-op success")
        print("[preflight] already removed - no-op success. See 1.txt.")
        return 0
    if failures:
        for failure in failures:
            log(f"preflight FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("lint-versions removal aborted: preflight failures; nothing modified")
        print("[preflight] FAILED - nothing was modified. See 1.txt.")
        return 2

    log("preflight passed: targets exist, package.json/README references verified, no external referers")
    print("[preflight] OK")

    # Backups.
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / f"batch1b-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for target in DELETE_FILES:
        shutil.copy2(target, backup_dir / target.name)
    shutil.copy2(PACKAGE_JSON, backup_dir / "package.json")
    shutil.copy2(README, backup_dir / "README.md")
    log(f"backups written to {backup_dir}")
    print(f"[backup] {backup_dir}")

    # 1. Delete the three files.
    for target in DELETE_FILES:
        target.unlink()
        log(f"deleted {target.relative_to(REPO_ROOT)}")
        print(f"[delete] {target.relative_to(REPO_ROOT)}")

    # 2. Edit package.json and README.md.
    try:
        pkg_text = PACKAGE_JSON.read_text(encoding="utf-8")
        for line in PACKAGE_JSON_LINES:
            if pkg_text.count(line) != 1:
                raise RuntimeError(f"package.json: line no longer unique: {line.strip()!r}")
            pkg_text = pkg_text.replace(line, "", 1)
        atomic_write(PACKAGE_JSON, pkg_text)
        json.loads(pkg_text)  # must stay valid JSON
        log("package.json: removed lint:versions and lint:versions:fix script entries")
        print("[edit] package.json")

        readme_text = README.read_text(encoding="utf-8")
        if readme_text.count(README_LINE) != 1:
            raise RuntimeError("README.md: table row no longer unique")
        atomic_write(README, readme_text.replace(README_LINE, "", 1))
        log("README.md: removed lint:versions table row")
        print("[edit] README.md")
    except (RuntimeError, json.JSONDecodeError) as error:
        log(f"edit FAILED: {error}; rolling back")
        print(f"[edit] FAILED - rolling back: {error}")
        for target in DELETE_FILES:
            shutil.copy2(backup_dir / target.name, target)
        shutil.copy2(backup_dir / "package.json", PACKAGE_JSON)
        shutil.copy2(backup_dir / "README.md", README)
        log("rollback complete: deleted files and edits restored")
        return 3

    # 3. Post-change residue scan; failure rolls everything back.
    residue = residue_scan()
    if residue:
        for item in residue:
            log(f"post-change residue FAILED: {item}")
            print(f"  FAIL {item}")
        for target in DELETE_FILES:
            shutil.copy2(backup_dir / target.name, target)
        shutil.copy2(backup_dir / "package.json", PACKAGE_JSON)
        shutil.copy2(backup_dir / "README.md", README)
        log("rollback complete: all deletions and edits restored")
        print("[rollback] everything restored. See 1.txt.")
        return 4
    log("post-change residue scan passed (only the inert generator marker remains, deferred to batch 3)")
    print("[residue] OK")

    log("lint-versions chain removal: SUCCESS")
    print("[done] removal completed. See 1.txt for the full log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
