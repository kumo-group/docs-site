#!/usr/bin/env python3
"""
Rewrite src/lib/page-footer-items.test.ts as a test scaffold.

The implementation (src/lib/page-footer-items.ts) is live production code -
every page's prev/next footer navigation - and stays untouched. The test
suite, however, validated it against a fictional page tree (/postgres,
/orm/v6, /orm/v7 version folders, prisma-client-reference, a status.kumose.cc
external link, and the `fallback` layout) that does not exist in the real
content tree (shark/turalyon/melon, plain children).

User decision (2026-12-27): delete the fake data entirely, do NOT invent
replacement data, keep the test framework as a scaffold. Real-tree test cases
are rebuilt after batch 2 reworks the versioned-sidebar-tree dependency.

Safety contract: preflight before any change (fail => no modification),
backup, atomic rewrite, post-write validation, rollback on failure, log to
1.txt (write-only). Idempotent via the scaffold marker comment.

Run from the repository root:
  python3 scripts/migrate_kumo_footer_test.py
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = REPO_ROOT / "1.txt"
BACKUP_ROOT = REPO_ROOT / ".migration-backups"

TEST_FILE = REPO_ROOT / "src" / "lib" / "page-footer-items.test.ts"

# Marker for idempotence: the first line of the scaffold.
SCAFFOLD_MARKER = "Test scaffold for getPageFooterItems."

# New file content (raw string: exact TS source).
TEST_NEW = r'''// Test scaffold for getPageFooterItems.
//
// The original suite validated getPageFooterItems against a fictional page
// tree (/postgres, /orm/v6 and /orm/v7 version folders, prisma-client-
// reference pages, a status.kumose.cc external link) that does not exist in
// the real content tree (shark/turalyon/melon, plain children). The fake
// tree data was removed and must not be re-invented: rebuild these cases
// from the actual source.pageTree after batch 2 reworks the
// versioned-sidebar-tree dependency that getPageFooterItems relies on.
import assert from "node:assert/strict";
import test from "node:test";
import type * as PageTree from "fumadocs-core/page-tree";
// @ts-expect-error Node's TypeScript test runner requires the explicit extension.
import { getPageFooterItems } from "./page-footer-items.ts";

export type _PageTree = PageTree.Root;
export type _Assert = typeof assert;
export const _test = test;
export const _getPageFooterItems = getPageFooterItems;
'''

# Anchors that must appear exactly once in the CURRENT file (proves we are
# rewriting the expected pre-migration content).
CURRENT_ANCHORS = [
    'import { getPageFooterItems } from "./page-footer-items.ts";',
    "function buildTree(): PageTree.Root {",
    "test(",
]

# Post-write validation: imports and exports intact.
REQUIRED_SNIPPETS = [
    'import assert from "node:assert/strict";',
    'import test from "node:test";',
    'import type * as PageTree from "fumadocs-core/page-tree";',
    'import { getPageFooterItems } from "./page-footer-items.ts";',
    "export const _getPageFooterItems = getPageFooterItems;",
    SCAFFOLD_MARKER,
]

# Fictional-data residue: must be zero after the rewrite.
RESIDUE_PATTERNS = [
    re.compile(r"prisma", re.IGNORECASE),
    re.compile(r"/postgres"),
    re.compile(r"orm/v[67]"),
    re.compile(r"status\.kumose\.cc"),
    re.compile(r"Kumo ORM"),
    re.compile(r"fallback"),
]


def log(message: str) -> None:
    """Append a log line to 1.txt (write-only; never read back)."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def preflight() -> tuple[list[str], bool]:
    """Run all pre-change checks. Returns (failures, already_done)."""
    failures: list[str] = []

    if not TEST_FILE.is_file():
        return [f"missing target file: {TEST_FILE.relative_to(REPO_ROOT)}"], False
    if not os.access(TEST_FILE, os.R_OK):
        return [f"unreadable target file: {TEST_FILE.relative_to(REPO_ROOT)}"], False

    text = TEST_FILE.read_text(encoding="utf-8")

    # Idempotence: scaffold already present => no-op success.
    if SCAFFOLD_MARKER in text:
        return [], True

    # Anchor presence (test( counted as a minimum, not exact).
    for anchor in CURRENT_ANCHORS[:-1]:
        if text.count(anchor) != 1:
            failures.append(
                f"{TEST_FILE.relative_to(REPO_ROOT)}: anchor not exactly once: {anchor!r}"
            )
    test_count = text.count(CURRENT_ANCHORS[-1])
    if test_count != 7:
        failures.append(
            f"{TEST_FILE.relative_to(REPO_ROOT)}: expected exactly 7 test() calls, found {test_count}"
        )

    return failures, False


def validate(content: str) -> list[str]:
    failures: list[str] = []
    for snippet in REQUIRED_SNIPPETS:
        if snippet not in content:
            failures.append(f"required snippet missing: {snippet!r}")
    # The scaffold header documents WHAT was removed (fictional tree names) so
    # future readers know not to re-invent it; scan only the code below the
    # header comment for residue.
    header_end = content.index('import assert from "node:assert/strict";')
    code_body = content[header_end:]
    for pattern in RESIDUE_PATTERNS:
        for match in pattern.finditer(code_body):
            line_no = content.count("\n", 0, match.start()) + 1
            failures.append(
                f"{TEST_FILE.relative_to(REPO_ROOT)}: residue {pattern.pattern!r} at line {line_no}"
            )
    # No test cases remain (scaffold is intentionally empty).
    if re.search(r"^test\(", content, re.MULTILINE):
        failures.append("scaffold still contains test( declarations")
    return failures


def atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(path.name + ".tmp-migration")
    with open(tmp_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def main() -> int:
    log("batch1c page-footer-items test scaffold rewrite: starting")
    print("[preflight] running pre-change checks ...")

    failures, already_done = preflight()
    if already_done:
        log("page-footer-items test rewrite: scaffold already present; no-op success")
        print("[preflight] already migrated - no-op success. See 1.txt.")
        return 0
    if failures:
        for failure in failures:
            log(f"preflight FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("page-footer-items test rewrite aborted: preflight failures; nothing modified")
        print("[preflight] FAILED - nothing was modified. See 1.txt.")
        return 2

    log("preflight passed: target readable, anchors present")
    print("[preflight] OK")

    # Backup.
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / f"batch1c-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEST_FILE, backup_dir / TEST_FILE.name)
    log(f"backup written to {backup_dir}")
    print(f"[backup] {backup_dir}")

    # Validate the new content before writing.
    failures = validate(TEST_NEW)
    if failures:
        for failure in failures:
            log(f"validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("page-footer-items test rewrite aborted: validation failures; nothing modified")
        print("[validation] FAILED - nothing was modified. See 1.txt.")
        return 3
    log("content validation passed: imports intact, zero fictional residue")
    print("[validation] OK")

    # Atomic rewrite.
    try:
        atomic_write(TEST_FILE, TEST_NEW)
    except OSError as error:
        log(f"atomic write FAILED: {error}")
        print(f"[write] FAILED - rolling back: {error}")
        shutil.copy2(backup_dir / TEST_FILE.name, TEST_FILE)
        log("rollback complete after write failure")
        return 4

    # Post-write re-read validation; failure rolls back.
    on_disk_failures = validate(TEST_FILE.read_text(encoding="utf-8"))
    if on_disk_failures:
        for failure in on_disk_failures:
            log(f"post-write validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        shutil.copy2(backup_dir / TEST_FILE.name, TEST_FILE)
        log("rollback complete: file restored from backup")
        print("[rollback] file restored. See 1.txt.")
        return 5
    log("post-write validation passed on re-read file")

    old = (backup_dir / TEST_FILE.name).read_text(encoding="utf-8")
    old_lines = old.count("\n") + 1
    new_lines = TEST_NEW.count("\n") + 1
    log(
        f"migrated {TEST_FILE.relative_to(REPO_ROOT)}: "
        f"{old_lines} -> {new_lines} lines (fake tree data and 8 cases removed, scaffold kept)"
    )
    print(f"[write] {TEST_FILE.relative_to(REPO_ROOT)}: {old_lines} -> {new_lines} lines")

    log("page-footer-items test scaffold rewrite: SUCCESS")
    print("[done] rewrite completed. See 1.txt for the full log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
