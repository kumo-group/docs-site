#!/usr/bin/env python3
"""
Remove the vlt package-manager tab target, its converter, and its test.

Facts established before deletion (2026-12-27):
  * src/lib/npm-to-vlt.ts converts npm code blocks to the `vlt` package
    manager's commands. It has exactly ONE production consumer:
    source.config.ts registers it as the 5th entry of
    remarkNpmOptions.packageManagers (npm/pnpm/yarn/bun/vlt).
  * The npm/pnpm/yarn/bun tab machinery (convertLine, persist, remarkNpmOptions)
    is generic infrastructure and stays. The vlt target is removed: content
    has zero vlt mentions and no npm command tabs at all (the site documents
    Go projects installed via `go get`).
  * User decision: remove the vlt target + implementation + test; keep the
    four-tab generic mechanism.

Changes:
  1. source.config.ts: drop the `import { npmToVlt } from "@/lib/npm-to-vlt";`
     line and the `{ command: npmToVlt, name: "vlt" },` packageManagers entry.
  2. Delete src/lib/npm-to-vlt.ts.
  3. Delete src/lib/npm-to-vlt.test.ts.

Safety contract: preflight before any change (fail => no modification),
backup, atomic edits + deletions, post-change residue scan, rollback on any
failure, log to 1.txt (write-only). Idempotent via file absence + no vlt entry.

Run from the repository root:
  python3 scripts/migrate_kumo_remove_npm_vlt.py
"""

from __future__ import annotations

import os
import shutil
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = REPO_ROOT / "1.txt"
BACKUP_ROOT = REPO_ROOT / ".migration-backups"

IMPL_FILE = REPO_ROOT / "src" / "lib" / "npm-to-vlt.ts"
TEST_FILE = REPO_ROOT / "src" / "lib" / "npm-to-vlt.test.ts"
SOURCE_CONFIG = REPO_ROOT / "source.config.ts"

DELETE_FILES = [IMPL_FILE, TEST_FILE]

IMPORT_LINE = 'import { npmToVlt } from "@/lib/npm-to-vlt";\n'
VLT_ENTRY = '        { command: npmToVlt, name: "vlt" },\n'

# Exclusions shared by the referer scan and the residue scan.
SCAN_EXCLUDES = (
    ".migration-backups/",
    "1.txt",
    "scripts/migrate_kumo_remove_npm_vlt.py",
    ".git/",
    "node_modules/",
    ".next/",
    ".source/",
    "tsconfig.tsbuildinfo",
)


def log(message: str) -> None:
    """Append a log line to 1.txt (write-only; never read back)."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def iter_text_files():
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if any(rel == excl or rel.startswith(excl) for excl in SCAN_EXCLUDES):
            continue
        try:
            yield rel, path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue


def preflight() -> tuple[list[str], bool]:
    """Run all pre-change checks. Returns (failures, already_done)."""
    failures: list[str] = []

    # Idempotence: both lib files gone AND source.config has no vlt entry.
    if (
        all(not path.exists() for path in DELETE_FILES)
        and VLT_ENTRY not in SOURCE_CONFIG.read_text(encoding="utf-8")
    ):
        return [], True

    # Deletion targets must exist and be readable.
    for target in DELETE_FILES:
        if not target.is_file():
            failures.append(f"missing deletion target: {target.relative_to(REPO_ROOT)}")
        elif not os.access(target, os.R_OK):
            failures.append(f"unreadable deletion target: {target.relative_to(REPO_ROOT)}")
    if failures:
        return failures, False

    # source.config.ts anchors: import line and vlt entry exactly once each.
    config_text = SOURCE_CONFIG.read_text(encoding="utf-8")
    if config_text.count(IMPORT_LINE) != 1:
        failures.append("source.config.ts: npmToVlt import line not exactly once")
    if config_text.count(VLT_ENTRY) != 1:
        failures.append('source.config.ts: vlt packageManagers entry not exactly once')

    # No OTHER file may reference npmToVlt / npm-to-vlt (the two targets and
    # source.config.ts are the only allowed ones).
    allowed = {"src/lib/npm-to-vlt.ts", "src/lib/npm-to-vlt.test.ts", "source.config.ts"}
    for rel, text in iter_text_files():
        if rel in allowed:
            continue
        for needle in ("npmToVlt", "npm-to-vlt"):
            if needle in text:
                failures.append(f"{rel}: unexpected reference to {needle!r}")

    return failures, False


def residue_scan() -> list[str]:
    """Post-change scan: no npmToVlt / npm-to-vlt mentions anywhere."""
    problems: list[str] = []
    for rel, text in iter_text_files():
        for needle in ("npmToVlt", "npm-to-vlt"):
            if needle in text:
                problems.append(f"{rel}: residue {needle!r}")
    return problems


def atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(path.name + ".tmp-migration")
    with open(tmp_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def main() -> int:
    log("batch1d npm-to-vlt + vlt tab removal: starting")
    print("[preflight] running pre-change checks ...")

    failures, already_done = preflight()
    if already_done:
        log("npm-to-vlt removal: already applied; no-op success")
        print("[preflight] already removed - no-op success. See 1.txt.")
        return 0
    if failures:
        for failure in failures:
            log(f"preflight FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("npm-to-vlt removal aborted: preflight failures; nothing modified")
        print("[preflight] FAILED - nothing was modified. See 1.txt.")
        return 2

    log(
        "preflight passed: targets exist, source.config.ts anchors verified, "
        "no other referers found"
    )
    print("[preflight] OK")

    # Backup.
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / f"batch1d-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for target in DELETE_FILES:
        shutil.copy2(target, backup_dir / target.name)
    shutil.copy2(SOURCE_CONFIG, backup_dir / "source.config.ts")
    log(f"backups written to {backup_dir}")
    print(f"[backup] {backup_dir}")

    # 1. Edit source.config.ts (import line + vlt entry).
    try:
        config_text = SOURCE_CONFIG.read_text(encoding="utf-8")
        if config_text.count(IMPORT_LINE) != 1 or config_text.count(VLT_ENTRY) != 1:
            raise RuntimeError("source.config.ts anchors no longer unique")
        config_text = config_text.replace(IMPORT_LINE, "", 1).replace(VLT_ENTRY, "", 1)
        atomic_write(SOURCE_CONFIG, config_text)
        log("source.config.ts: removed npmToVlt import and vlt packageManagers entry")
        print("[edit] source.config.ts")
    except (RuntimeError, OSError) as error:
        log(f"source.config.ts edit FAILED: {error}; rolling back")
        print(f"[edit] FAILED - aborting before any deletion: {error}")
        shutil.copy2(backup_dir / "source.config.ts", SOURCE_CONFIG)
        return 3

    # 2. Delete the implementation and test files.
    for target in DELETE_FILES:
        target.unlink()
        log(f"deleted {target.relative_to(REPO_ROOT)}")
        print(f"[delete] {target.relative_to(REPO_ROOT)}")

    # 3. Post-change residue scan; failure restores everything.
    residue = residue_scan()
    if residue:
        for item in residue:
            log(f"post-change residue FAILED: {item}")
            print(f"  FAIL {item}")
        shutil.copy2(backup_dir / "source.config.ts", SOURCE_CONFIG)
        for target in DELETE_FILES:
            shutil.copy2(backup_dir / target.name, target)
        log("rollback complete: source.config.ts and both files restored")
        print("[rollback] everything restored. See 1.txt.")
        return 4
    log("post-change residue scan passed: no npmToVlt / npm-to-vlt references remain")
    print("[residue] OK")

    log("npm-to-vlt + vlt tab removal: SUCCESS")
    print("[done] removal completed. See 1.txt for the full log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
