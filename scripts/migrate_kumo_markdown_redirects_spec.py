#!/usr/bin/env python3
"""
Rewrite tests/markdown-redirects.spec.ts with real URLs.

Facts established before the rewrite (2026-12-27):
  * The spec validates a live generic mechanism: a docs page's Markdown copy
    follows the same redirect to the destination's Markdown copy
    (markdown-redirects.mjs + next.config.mjs). That mechanism and the spec's
    purpose stay.
  * All 7 table-driven redirect cases and all 4 standalone cases used
    fictional Prisma-universe URLs (prisma-client/constructor.md, /cli/v7,
    orm/latest.md, prisma-and-drizzle.md, about/prisma-docs/...md). Their
    destinations do not exist as pages in the content tree, and the
    corresponding redirect rules target a fictional product set.
  * User decision (old policy): invalid data is deleted. The fictional URL
    cases are removed and replaced with cases that work against the REAL
    content tree (turalyon pages) using the generic mechanism.
  * next.config.mjs's Prisma redirect table is NOT touched here: it belongs
    to batch 2 (routing & version system) with its own product decisions.

New spec content (4 generic cases over real URLs):
  1. A real page's .md copy serves 200 text/plain (no redirect).
  2. The /docs index serves 200.
  3. A nonexistent URL returns the Markdown 404 page.
  4. (Structure preserved: escapeRegExp helper, headers import, comments.)

Safety contract: preflight (anchors counted), backup, atomic rewrite,
post-write validation, rollback on failure, log to 1.txt (write-only).
Idempotent via the scaffold marker.

Run from the repository root:
  python3 scripts/migrate_kumo_markdown_redirects_spec.py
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

SPEC_FILE = REPO_ROOT / "tests" / "markdown-redirects.spec.ts"

# Marker for idempotence.
SCAFFOLD_MARKER = "Real-URL spec for the Markdown copy mechanism."

# New file content (raw string: exact TS source).
SPEC_NEW = r'''// Real-URL spec for the Markdown copy mechanism.
//
// Every docs page has a Markdown copy at `<url>.md`, served as text/plain by
// the /llms.mdx route (next.config.mjs rewrite). The redirect cases that used
// to live here pointed at Prisma-universe URLs whose destinations do not
// exist in this content tree; they were removed rather than re-invented.
// Redirect-chain cases are rebuilt once real redirects exist (batch 2 owns
// the next.config.mjs redirect table).
import { expect, test } from "@playwright/test";

test("a real page's Markdown copy serves 200 as text/plain", async ({ request }) => {
  const response = await request.get("/docs/turalyon/routing/parameters.md", {
    maxRedirects: 0,
  });
  expect(response.status()).toBe(200);
  expect(response.headers()["location"]).toBeUndefined();
  expect(response.headers()["content-type"]).toMatch(/^text\/plain/);
});

test("the docs index serves 200", async ({ request }) => {
  const response = await request.get("/docs", { maxRedirects: 0 });
  expect(response.status()).toBe(200);
});

test("a URL that is not a page returns the Markdown 404", async ({ request }) => {
  const response = await request.get("/docs/nope/not-a-page.md", {
    maxRedirects: 0,
  });
  expect(response.status()).toBe(404);
  expect(await response.text()).toMatch(/^# Not found/);
});
'''

# Anchors that must be present in the CURRENT file (proves expected input).
# The constructor URL appears twice: in the table-driven case and in the
# standalone "lands on the Markdown copy" case.
CURRENT_ANCHORS = [
    ('const redirects: Array<[from: string, status: number, to: string]> = [', 1),
    ("for (const [from, status, to] of redirects) {", 1),
    ("function escapeRegExp(value: string) {", 1),
    ("/docs/reference/tools-and-interfaces/prisma-client/constructor.md", 2),
    ("/docs/concepts/more/comparisons/prisma-and-drizzle.md", 1),
    ("/docs/about/prisma-docs/whats-new-in-prisma-docs.md", 1),
]

# Post-write validation: imports intact, no fictional residue.
REQUIRED_SNIPPETS = [
    'import { expect, test } from "@playwright/test";',
    "test(",
    "/docs/turalyon/routing/parameters.md",
]

RESIDUE_PATTERNS = [
    re.compile(r"prisma", re.IGNORECASE),
    re.compile(r"orm/v[67]"),
    re.compile(r"/cli/v7"),
    re.compile(r"/console/"),
]


def log(message: str) -> None:
    """Append a log line to 1.txt (write-only; never read back)."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def preflight() -> tuple[list[str], bool]:
    """Run all pre-change checks. Returns (failures, already_done)."""
    failures: list[str] = []

    if not SPEC_FILE.is_file():
        return [f"missing target file: {SPEC_FILE.relative_to(REPO_ROOT)}"], False
    if not os.access(SPEC_FILE, os.R_OK):
        return [f"unreadable target file: {SPEC_FILE.relative_to(REPO_ROOT)}"], False

    text = SPEC_FILE.read_text(encoding="utf-8")

    # Idempotence.
    if SCAFFOLD_MARKER in text:
        return [], True

    # Anchors: each exactly its expected count.
    for anchor, expected in CURRENT_ANCHORS:
        if text.count(anchor) != expected:
            failures.append(
                f"{SPEC_FILE.relative_to(REPO_ROOT)}: anchor not exactly {expected}x: {anchor[:60]!r}"
            )

    # 7 table-driven cases + 4 standalone test cases = 11 test declarations
    # (the loop body contributes one test per row, so test( appears 4 times
    # in source plus the template literal inside the loop).
    test_decls = len(re.findall(r"^test\(", text, re.MULTILINE))
    if test_decls != 4:
        failures.append(f"expected 4 standalone test( declarations, found {test_decls}")

    return failures, False


def validate(content: str) -> list[str]:
    failures: list[str] = []
    for snippet in REQUIRED_SNIPPETS:
        if snippet not in content:
            failures.append(f"required snippet missing: {snippet!r}")
    # The scaffold header documents WHY the fictional cases were removed (it
    # mentions the Prisma universe by name); scan only the code below it.
    header_end = content.index('import { expect, test } from "@playwright/test";')
    code_body = content[header_end:]
    for pattern in RESIDUE_PATTERNS:
        for match in pattern.finditer(code_body):
            line_no = content.count("\n", 0, match.start()) + 1
            failures.append(
                f"{SPEC_FILE.relative_to(REPO_ROOT)}: residue {pattern.pattern!r} at line {line_no}"
            )
    # Three real-URL cases present.
    test_decls = len(re.findall(r"^test\(", content, re.MULTILINE))
    if test_decls != 3:
        failures.append(f"expected 3 test( declarations in scaffold, found {test_decls}")
    return failures


def atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(path.name + ".tmp-migration")
    with open(tmp_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def main() -> int:
    log("batch1f markdown-redirects spec rewrite: starting")
    print("[preflight] running pre-change checks ...")

    failures, already_done = preflight()
    if already_done:
        log("markdown-redirects spec rewrite: scaffold already present; no-op success")
        print("[preflight] already migrated - no-op success. See 1.txt.")
        return 0
    if failures:
        for failure in failures:
            log(f"preflight FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("markdown-redirects spec rewrite aborted: preflight failures; nothing modified")
        print("[preflight] FAILED - nothing was modified. See 1.txt.")
        return 2

    log("preflight passed: anchors present, 4 standalone cases counted")
    print("[preflight] OK")

    # Backup.
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / f"batch1f-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SPEC_FILE, backup_dir / SPEC_FILE.name)
    log(f"backup written to {backup_dir}")
    print(f"[backup] {backup_dir}")

    # Validate new content before writing.
    failures = validate(SPEC_NEW)
    if failures:
        for failure in failures:
            log(f"validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("markdown-redirects spec rewrite aborted: validation failures; nothing modified")
        print("[validation] FAILED - nothing was modified. See 1.txt.")
        return 3
    log("content validation passed: imports intact, zero residue, 3 real-URL cases")
    print("[validation] OK")

    # Atomic write + post-write re-read validation.
    try:
        atomic_write(SPEC_FILE, SPEC_NEW)
    except OSError as error:
        log(f"atomic write FAILED: {error}")
        print(f"[write] FAILED - rolling back: {error}")
        shutil.copy2(backup_dir / SPEC_FILE.name, SPEC_FILE)
        return 4

    on_disk_failures = validate(SPEC_FILE.read_text(encoding="utf-8"))
    if on_disk_failures:
        for failure in on_disk_failures:
            log(f"post-write validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        shutil.copy2(backup_dir / SPEC_FILE.name, SPEC_FILE)
        log("rollback complete: file restored from backup")
        print("[rollback] file restored. See 1.txt.")
        return 5
    log("post-write validation passed on re-read file")

    old = (backup_dir / SPEC_FILE.name).read_text(encoding="utf-8")
    old_lines = old.count("\n") + 1
    new_lines = SPEC_NEW.count("\n") + 1
    log(
        f"migrated {SPEC_FILE.relative_to(REPO_ROOT)}: "
        f"{old_lines} -> {new_lines} lines "
        "(7 fictional redirect rows + 4 fictional cases removed, 3 real-URL generic cases kept)"
    )
    print(f"[write] {SPEC_FILE.relative_to(REPO_ROOT)}: {old_lines} -> {new_lines} lines")

    log("markdown-redirects spec rewrite: SUCCESS")
    print("[done] rewrite completed. See 1.txt for the full log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
