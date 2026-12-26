#!/usr/bin/env python3
"""
Kumo-ize tests/reference-page-size.spec.ts.

The spec checks that long reference pages stay under 2 MB of HTML. That
mechanism is generic and stays. The two URLs it used pointed at Prisma
reference pages that do not exist in this content tree.

User decision (2026-12-27): keep the cases, replace the URLs with real
Kumo API pages that exist: /docs/turalyon/api and /docs/melon/api.

Safety contract: preflight, backup, atomic rewrite, post-write validation,
rollback on failure, log to 1.txt (write-only). Idempotent via prisma-absence.

Run from the repository root:
  python3 scripts/migrate_kumo_reference_page_size_spec.py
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

SPEC_FILE = REPO_ROOT / "tests" / "reference-page-size.spec.ts"

OLD_URLS = [
    '"/docs/orm/v7/reference/prisma-client-reference"',
    '"/docs/orm/v7/reference/prisma-schema-reference"',
]
NEW_URLS = [
    '"/docs/turalyon/api"',
    '"/docs/melon/api"',
]

REQUIRED_SNIPPETS = [
    'import { expect, test } from "@playwright/test";',
    "const MAX_BYTES = 2_000_000;",
    '"/docs/turalyon/api"',
    '"/docs/melon/api"',
]

RESIDUE_PATTERNS = [
    re.compile(r"prisma", re.IGNORECASE),
    re.compile(r"orm/v[67]"),
]


def log(message: str) -> None:
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def preflight() -> tuple[list[str], bool]:
    failures: list[str] = []

    if not SPEC_FILE.is_file():
        return [f"missing target file: {SPEC_FILE.relative_to(REPO_ROOT)}"], False
    if not os.access(SPEC_FILE, os.R_OK):
        return [f"unreadable target file: {SPEC_FILE.relative_to(REPO_ROOT)}"], False

    text = SPEC_FILE.read_text(encoding="utf-8")

    if not re.search(r"prisma", text, re.IGNORECASE):
        return [], True

    for url in OLD_URLS:
        if text.count(url) != 1:
            failures.append(f"old URL not exactly once: {url}")

    if "const MAX_BYTES = 2_000_000;" not in text:
        failures.append("MAX_BYTES constant missing")
    if text.count("test(") != 1:
        failures.append(f"expected 1 test( declaration, found {text.count('test(')}")

    # Real pages must exist so the replacement URLs are not invented.
    for rel in (
        "content/docs/turalyon/api/index.mdx",
        "content/docs/melon/api/index.mdx",
    ):
        if not (REPO_ROOT / rel).is_file():
            failures.append(f"replacement page missing: {rel}")

    return failures, False


def apply(text: str) -> str:
    for old, new in zip(OLD_URLS, NEW_URLS):
        if text.count(old) != 1:
            raise RuntimeError(f"old URL count drifted: {old}")
        text = text.replace(old, new, 1)
    return text


def validate(content: str) -> list[str]:
    failures: list[str] = []
    for snippet in REQUIRED_SNIPPETS:
        if snippet not in content:
            failures.append(f"required snippet missing: {snippet!r}")
    for pattern in RESIDUE_PATTERNS:
        for match in pattern.finditer(content):
            line_no = content.count("\n", 0, match.start()) + 1
            failures.append(
                f"{SPEC_FILE.relative_to(REPO_ROOT)}: residue {pattern.pattern!r} at line {line_no}"
            )
    if content.count("test(") != 1:
        failures.append("test( declaration count changed")
    return failures


def atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(path.name + ".tmp-migration")
    with open(tmp_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def main() -> int:
    log("batch1g reference-page-size spec kumo-ization: starting")
    print("[preflight] running pre-change checks ...")

    failures, already_done = preflight()
    if already_done:
        log("reference-page-size spec: no prisma residue; no-op success")
        print("[preflight] already migrated - no-op success. See 1.txt.")
        return 0
    if failures:
        for failure in failures:
            log(f"preflight FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("reference-page-size spec aborted: preflight failures; nothing modified")
        print("[preflight] FAILED - nothing was modified. See 1.txt.")
        return 2

    log("preflight passed: old URLs present, replacement pages exist")
    print("[preflight] OK")

    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / f"batch1g-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SPEC_FILE, backup_dir / SPEC_FILE.name)
    log(f"backup written to {backup_dir}")
    print(f"[backup] {backup_dir}")

    try:
        new_text = apply(SPEC_FILE.read_text(encoding="utf-8"))
    except RuntimeError as error:
        log(f"transform FAILED: {error}")
        print(f"[transform] FAILED - {error}")
        return 3

    failures = validate(new_text)
    if failures:
        for failure in failures:
            log(f"validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("reference-page-size spec aborted: validation failures; nothing modified")
        print("[validation] FAILED - nothing was modified. See 1.txt.")
        return 4
    log("transform validation passed: new URLs present, zero residue")
    print("[validation] OK")

    try:
        atomic_write(SPEC_FILE, new_text)
    except OSError as error:
        log(f"atomic write FAILED: {error}")
        print(f"[write] FAILED - rolling back: {error}")
        shutil.copy2(backup_dir / SPEC_FILE.name, SPEC_FILE)
        return 5

    on_disk_failures = validate(SPEC_FILE.read_text(encoding="utf-8"))
    if on_disk_failures:
        for failure in on_disk_failures:
            log(f"post-write validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        shutil.copy2(backup_dir / SPEC_FILE.name, SPEC_FILE)
        log("rollback complete: file restored from backup")
        print("[rollback] file restored. See 1.txt.")
        return 6
    log("post-write validation passed on re-read file")
    log(
        "migrated tests/reference-page-size.spec.ts: "
        "prisma-client-reference -> /docs/turalyon/api, "
        "prisma-schema-reference -> /docs/melon/api"
    )
    print("[write] tests/reference-page-size.spec.ts: 2 URLs replaced")

    log("reference-page-size spec kumo-ization: SUCCESS")
    print("[done] migration completed. See 1.txt for the full log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
