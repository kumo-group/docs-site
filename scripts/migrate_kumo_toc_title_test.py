#!/usr/bin/env python3
"""
Kumo-ize the sample values in src/lib/toc-title.test.ts.

The test validates a live generic mechanism (stripTocLinks: TOC anchor
unwrapping) and its 8 cases stay as they are. Only the fictional Prisma /
renamed-product sample values are replaced with real, existing Kumo content
references, so the file carries no prisma residue.

User decision (2026-12-27): keep cases and mechanism; replace fictional
samples with Kumo ones; the goal is removing prisma from this file.

Replacements (old -> new), each verified to exist in the content tree:
  "Error reference"                          -> "Route parameters"
  /orm/v7/reference/error-reference          -> /turalyon/routing/parameters
  "Kumo ORM error reference"                 -> "Turalyon route parameters"
  `prisma migrate dev` (inline code)         -> `go get turalyon`
  /console/more/feature-maturity#early-access-> /melon/modules/structure
  "Early Access"                             -> "Module structure"
  `prisma` (nested inline code)              -> `turalyon`
  "Kumo 7 CLI"                               -> "Turalyon 2 CLI"

Safety contract: preflight (anchors counted), backup, exact-count string
replacement (not global regex), atomic write, post-write validation
(8 cases intact, zero residue, all new samples present), rollback on
failure, log to 1.txt (write-only). Idempotent via prisma-absence check.

Run from the repository root:
  python3 scripts/migrate_kumo_toc_title_test.py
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

TEST_FILE = REPO_ROOT / "src" / "lib" / "toc-title.test.ts"

# Exact-count replacements: (old snippet, new snippet, expected occurrences).
# Order matters only for logging; counts are exact so no global replace is
# needed. "prisma" alone is handled AFTER "prisma migrate dev" by exact
# string distinctness (the longer literal does not contain the shorter as an
# identical substring match target because counts are checked per literal).
REPLACEMENTS: list[tuple[str, str, int]] = [
    ('render("Error reference")', 'render("Route parameters")', 1),
    ('"<span>Error reference</span>"', '"<span>Route parameters</span>"', 1),
    ('{ href: "/orm/v7/reference/error-reference" }', '{ href: "/turalyon/routing/parameters" }', 1),
    ('"Kumo ORM error reference",', '"Turalyon route parameters",', 1),
    ('"<span>Kumo ORM error reference</span>"', '"<span>Turalyon route parameters</span>"', 1),
    ('"prisma migrate dev"', '"go get turalyon"', 1),
    ('<code>prisma migrate dev</code> options', '<code>go get turalyon</code> options', 1),
    ('{ key: "a", href: "/console/more/feature-maturity#early-access" }', '{ key: "a", href: "/melon/modules/structure" }', 1),
    ('"Early Access",', '"Module structure",', 1),
    ('"platform ("', '"modules ("', 1),
    ('"<span>platform (Early Access)</span>"', '"<span>modules (Module structure)</span>"', 1),
    ('createElement("code", null, "prisma")', 'createElement("code", null, "turalyon")', 1),
    ('<code>prisma</code> <strong>dev</strong>', '<code>turalyon</code> <strong>dev</strong>', 1),
    ('["Kumo ", 7, " CLI"]', '["Turalyon ", 2, " CLI"]', 1),
    ('"<span>Kumo 7 CLI</span>"', '"<span>Turalyon 2 CLI</span>"', 1),
]

# Post-write validation: no fictional residue in the file.
RESIDUE_PATTERNS = [
    re.compile(r"prisma", re.IGNORECASE),
    re.compile(r"Kumo ORM"),
    re.compile(r"orm/v[67]"),
    re.compile(r"/console/"),
]

# The test must still contain 8 test( declarations.
TEST_COUNT = 8

# Imports that must stay intact.
REQUIRED_SNIPPETS = [
    'import { stripTocLinks } from "./toc-title.ts";',
    "test(",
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

    # Idempotence: no prisma left => already migrated.
    if not re.search(r"prisma", text, re.IGNORECASE):
        return [], True

    # 8 test cases intact.
    test_count = text.count("test(")
    if test_count != TEST_COUNT:
        failures.append(f"expected exactly {TEST_COUNT} test( occurrences, found {test_count}")

    # Imports intact.
    for snippet in REQUIRED_SNIPPETS:
        if snippet not in text:
            failures.append(f"required snippet missing: {snippet!r}")

    # Each old snippet present exactly as many times as expected.
    for old, _, expected in REPLACEMENTS:
        actual = text.count(old)
        if actual != expected:
            failures.append(
                f"anchor {old[:60]!r}...: expected {expected} occurrence(s), found {actual}"
            )

    return failures, False


def validate(content: str) -> list[str]:
    """Post-write validation of the rewritten file."""
    failures: list[str] = []
    if content.count("test(") != TEST_COUNT:
        failures.append(f"test case count changed: {content.count('test(')} != {TEST_COUNT}")
    for snippet in REQUIRED_SNIPPETS:
        if snippet not in content:
            failures.append(f"required snippet missing: {snippet!r}")
    for pattern in RESIDUE_PATTERNS:
        for match in pattern.finditer(content):
            line_no = content.count("\n", 0, match.start()) + 1
            failures.append(
                f"{TEST_FILE.relative_to(REPO_ROOT)}: residue {pattern.pattern!r} at line {line_no}"
            )
    # All new samples present.
    for _, new, expected in REPLACEMENTS:
        if content.count(new) != expected:
            failures.append(
                f"new snippet {new[:60]!r}...: expected {expected} occurrence(s), found {content.count(new)}"
            )
    return failures


def atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(path.name + ".tmp-migration")
    with open(tmp_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def main() -> int:
    log("batch1e toc-title test sample kumo-ization: starting")
    print("[preflight] running pre-change checks ...")

    failures, already_done = preflight()
    if already_done:
        log("toc-title test kumo-ization: no prisma residue; no-op success")
        print("[preflight] already migrated - no-op success. See 1.txt.")
        return 0
    if failures:
        for failure in failures:
            log(f"preflight FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("toc-title test kumo-ization aborted: preflight failures; nothing modified")
        print("[preflight] FAILED - nothing was modified. See 1.txt.")
        return 2

    log("preflight passed: 8 cases intact, all replacement anchors at exact counts")
    print("[preflight] OK")

    # Backup.
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / f"batch1e-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEST_FILE, backup_dir / TEST_FILE.name)
    log(f"backup written to {backup_dir}")
    print(f"[backup] {backup_dir}")

    # Apply exact-count replacements.
    new_text = TEST_FILE.read_text(encoding="utf-8")
    for old, new, expected in REPLACEMENTS:
        if new_text.count(old) != expected:
            # A previous replacement in this run altered the count; abort.
            failure = f"mid-run count drift for {old[:60]!r}..."
            log(f"transform FAILED: {failure}")
            print(f"[transform] FAILED - {failure}")
            return 3
        new_text = new_text.replace(old, new, expected)

    # Validate before writing.
    failures = validate(new_text)
    if failures:
        for failure in failures:
            log(f"validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("toc-title test kumo-ization aborted: validation failures; nothing modified")
        print("[validation] FAILED - nothing was modified. See 1.txt.")
        return 4
    log("transform validation passed: 8 cases intact, zero residue, new samples present")
    print("[validation] OK")

    # Atomic write + post-write re-read.
    try:
        atomic_write(TEST_FILE, new_text)
    except OSError as error:
        log(f"atomic write FAILED: {error}")
        print(f"[write] FAILED - rolling back: {error}")
        shutil.copy2(backup_dir / TEST_FILE.name, TEST_FILE)
        return 5

    on_disk_failures = validate(TEST_FILE.read_text(encoding="utf-8"))
    if on_disk_failures:
        for failure in on_disk_failures:
            log(f"post-write validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        shutil.copy2(backup_dir / TEST_FILE.name, TEST_FILE)
        log("rollback complete: file restored from backup")
        print("[rollback] file restored. See 1.txt.")
        return 6
    log("post-write validation passed on re-read file")

    old_src = (backup_dir / TEST_FILE.name).read_text(encoding="utf-8")
    changes = sum(1 for old, _, _ in REPLACEMENTS if old in old_src)
    log(
        f"migrated {TEST_FILE.relative_to(REPO_ROOT)}: "
        f"{len(REPLACEMENTS)} sample replacements applied, 8 test cases preserved"
    )
    print(f"[write] {TEST_FILE.relative_to(REPO_ROOT)}: {len(REPLACEMENTS)} replacements, 8 cases kept")

    log("toc-title test sample kumo-ization: SUCCESS")
    print("[done] migration completed. See 1.txt for the full log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
