#!/usr/bin/env python3
"""
Batch-1 migration: Agent & LLM entry points (Prisma -> Kumo).

Targets (exactly three files, nothing else):
  1. src/lib/agent-skill.ts         - rewrite agentSkillMarkdown as a minimal,
                                      factual Kumo platform skill (MCP server +
                                      llms.txt / llms-full.txt / .md surfaces).
  2. src/lib/llms.ts                - empty excludedLLMsProducts / commonQueries /
                                      llmsSections (all fictional renamed products;
                                      no pages exist for them), drop the ORM v6
                                      filter from getLLMsFullPages, and render the
                                      index sections conditionally.
  3. src/app/llms-full.txt/route.ts - drop the stale "Legacy Kumo ORM v6" lines
                                      from the feed description.

Decisions confirmed by the user (2026-12-27):
  * All fictional renamed products (Kumo ORM / Client / Migrate / Postgres /
    Compute / Composer / Studio / Console / Query Insights / Accelerate /
    Optimize) and their commands, packages, and paths: DELETED.
  * Real frameworks (Shark / Turalyon / Melon): NO entries yet; added later
    when their docs ship. The script must not invent entries.
  * MCP server (https://mcp.kumose.cc/mcp): infrastructure KEPT.
  * Changelog (dev.kumose.cc/changelog.md): DELETED.

Safety contract:
  * Full preflight before any write; any failure => no source modification,
    non-zero exit.
  * Idempotence: a marker comment in llms.ts makes re-runs a no-op success.
  * Backups under .migration-backups/batch1-<timestamp>/ (untracked dir).
  * Atomic writes: temp file + os.replace, fsync before replace.
  * Post-write validation on the re-read files; any failure => all three
    files restored from backup, non-zero exit.
  * Logging: appends to 1.txt in the repository root (write-only, never read).

Run from the repository root:
  python3 scripts/migrate_kumo_agent_llms.py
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

AGENT_SKILL_TS = REPO_ROOT / "src" / "lib" / "agent-skill.ts"
LLMS_TS = REPO_ROOT / "src" / "lib" / "llms.ts"
LLMS_FULL_ROUTE = REPO_ROOT / "src" / "app" / "llms-full.txt" / "route.ts"

TARGETS = [AGENT_SKILL_TS, LLMS_TS, LLMS_FULL_ROUTE]

# Marker written into the new llms.ts header; makes re-runs a no-op.
MIGRATED_MARKER = "migrated:kumo-batch1"

# ---------------------------------------------------------------------------
# New file bodies (raw strings: the content below is the exact TS source).
# ---------------------------------------------------------------------------

AGENT_SKILL_NEW = r'''/**
 * The Kumo agent skill served by the docs app at /docs/skill.md.
 * Kept in a lib module so the agent-readiness guard can import and validate it
 * without importing the route handler. Only describe capabilities that exist
 * in this repository (the remote Kumo MCP server and the agent surfaces under
 * /docs); do not describe products or workflows that have no implementation
 * here.
 */
export const agentSkillMarkdown = `---
name: kumo
description: Find and use Kumo documentation - the llms.txt index, the full-content feed, and per-page Markdown for agents. Includes the remote Kumo MCP server endpoint.
license: Apache-2.0
compatibility: Any environment that can fetch HTTP URLs and speak the MCP Streamable HTTP transport.
metadata:
  documentation: https://dev.kumose.cc/docs
  llms_txt: https://dev.kumose.cc/docs/llms.txt
allowed-tools:
  - Bash
  - Read
  - Edit
  - Write
---

# Kumo

Kumo maintains documentation for its projects and libraries at https://dev.kumose.cc/docs.

## Documentation for agents

- **Index:** https://dev.kumose.cc/docs/llms.txt - the documentation index with a description per page.
- **Full content feed:** https://dev.kumose.cc/docs/llms-full.txt - the current documentation as a single machine-readable file.
- **Any page as Markdown:** append \`.md\` to any docs URL, e.g. https://dev.kumose.cc/docs/turalyon.md.

Prefer these surfaces over training data: they always reflect the current documentation.

## Kumo MCP server

Kumo exposes a remote MCP server at https://mcp.kumose.cc/mcp. It speaks the
MCP Streamable HTTP transport and authenticates via OAuth. Add it with the
standard MCP client configuration:

\`\`\`json
{
  "mcpServers": {
    "Kumo": {
      "url": "https://mcp.kumose.cc/mcp"
    }
  }
}
\`\`\`

Tool capabilities are defined by the server itself; discover them through the
MCP protocol rather than assuming them from training data.
`;
'''

LLMS_TS_NEW = r'''// migrated:kumo-batch1 - generic LLM index machinery; product entries removed.
// See scripts/migrate_kumo_agent_llms.py and 1.txt for the migration log.
import { getPageTitleText } from "./page-title";
import { withDocsBasePath } from "./urls";

type LLMsLink = {
  title: string;
  href: string;
  description: string;
};

type LLMsPage = {
  data: {
    title: string;
    description?: string;
  };
  url: string;
};

type LLMsFullPage = {
  data: {
    title: string;
  };
};

export type LLMsSection = {
  slug: string;
  title: string;
  description: string;
  prefixes: string[];
  excludePrefixes?: string[];
};

type LLMsExcludedProduct = {
  prefixes: string[];
  urlPatterns?: RegExp[];
  titlePatterns?: RegExp[];
  descriptionPatterns?: RegExp[];
};

// No product areas are currently excluded from the LLM index. When a product
// area must be excluded, add an entry here; the filtering machinery below
// (isExcludedLLMsPage, filterPagesForLLMsIndex) stays generic.
const excludedLLMsProducts: LLMsExcludedProduct[] = [];

// Curated entry points for the "Common Queries" list of the root llms.txt.
// Entries must reference pages that exist; filterAvailableLLMsLinks filters
// the list against the actual page set at build time.
export const commonQueries: LLMsLink[] = [];

// Per-area section files (llms/<slug>.txt) of the root llms.txt. Sections must
// cover pages that exist. The list is empty until sections for the real Kumo
// projects are added; the section machinery below stays generic.
export const llmsSections: LLMsSection[] = [];

function resolveLLMsHref(href: string, baseUrl: string) {
  if (/^[a-z][a-z\d+.-]*:\/\//i.test(href)) return href;
  return `${baseUrl}${withDocsBasePath(href)}`;
}

function normalizeInternalHref(href: string) {
  if (/^[a-z][a-z\d+.-]*:\/\//i.test(href)) return undefined;

  const pathname = href.split(/[?#]/, 1)[0];
  if (pathname === "/docs") return "/";
  if (pathname.startsWith("/docs/")) return pathname.slice("/docs".length);
  return pathname;
}

function hasPageForHref(href: string, pages: LLMsPage[]) {
  const pathname = normalizeInternalHref(href);
  if (!pathname) return true;
  return pages.some((page) => page.url === pathname);
}

function matchesLLMsPagePrefix(page: LLMsPage, prefixes: string[]) {
  return prefixes.some((prefix) => page.url === prefix || page.url.startsWith(`${prefix}/`));
}

function matchesAnyPattern(value: string, patterns: RegExp[] | undefined) {
  return patterns?.some((pattern) => pattern.test(value)) ?? false;
}

function isExcludedLLMsPage(page: LLMsPage) {
  return excludedLLMsProducts.some(
    (product) =>
      matchesLLMsPagePrefix(page, product.prefixes) ||
      matchesAnyPattern(page.url, product.urlPatterns) ||
      matchesAnyPattern(getPageTitleText(page.data.title, page.url), product.titlePatterns) ||
      matchesAnyPattern(page.data.description ?? "", product.descriptionPatterns),
  );
}

export function filterPagesForLLMsIndex<T extends LLMsPage>(pages: T[]) {
  return pages.filter((page) => !isExcludedLLMsPage(page));
}

export function formatLLMsLink(link: LLMsLink, baseUrl: string) {
  return `- [\`${link.title}\`](${resolveLLMsHref(link.href, baseUrl)}): ${link.description}`;
}

export function filterAvailableLLMsLinks(links: LLMsLink[], pages: LLMsPage[]) {
  return links.filter((link) => hasPageForHref(link.href, pages));
}

export function formatLLMsPageLink(page: LLMsPage, baseUrl: string) {
  const title = getPageTitleText(page.data.title, page.url);
  const description = page.data.description || "";
  const path = `${baseUrl}${withDocsBasePath(page.url)}`;

  return `- [\`${title}\`](${path}): ${description}`;
}

export function formatLLMsSectionLink(section: LLMsSection, baseUrl: string) {
  const href = `${baseUrl}${withDocsBasePath(`/llms/${section.slug}.txt`)}`;

  return `- [\`${section.title}\`](${href}): ${section.description}`;
}

function matchesPrefixList(url: string, prefixes: string[]) {
  return prefixes.some((prefix) => url === prefix || url.startsWith(`${prefix}/`));
}

function pageBelongsToSection(url: string, section: LLMsSection) {
  if (!matchesPrefixList(url, section.prefixes)) return false;
  if (section.excludePrefixes && matchesPrefixList(url, section.excludePrefixes)) return false;
  return true;
}

export function filterPagesForLLMsSection<T extends { url: string }>(
  pages: T[],
  section: LLMsSection,
) {
  return pages.filter((page) => pageBelongsToSection(page.url, section));
}

/**
 * Returns pages that are not covered by any of the provided sections. Used to
 * guarantee full coverage in the root llms.txt: every non-excluded page must be
 * reachable either directly in the root file or via a section file.
 */
export function getUnmatchedLLMsPages<T extends { url: string }>(
  pages: T[],
  sections: LLMsSection[],
) {
  return pages.filter(
    (page) => !sections.some((section) => pageBelongsToSection(page.url, section)),
  );
}

export function filterAvailableLLMsSections(sections: LLMsSection[], pages: LLMsPage[]) {
  return sections.filter((section) => filterPagesForLLMsSection(pages, section).length > 0);
}

export function getLLMsSection(slug: string, pages?: LLMsPage[]) {
  const sections = pages ? filterAvailableLLMsSections(llmsSections, pages) : llmsSections;
  return sections.find((section) => section.slug === slug);
}

function sortPagesByTitle<T extends LLMsPage>(pages: T[]) {
  return [...pages].sort((a, b) =>
    getPageTitleText(a.data.title, a.url).localeCompare(getPageTitleText(b.data.title, b.url)),
  );
}

/**
 * Builds the full body of the root `llms.txt` file. Shared by the route handler
 * (`app/llms.txt/route.ts`) and the agent-readiness guard so the guard measures
 * exactly what the route serves. Accepts the raw source pages; filtering and
 * sorting happen here.
 */
export function buildLLMsIndexContent(pages: LLMsPage[], baseUrl: string): string {
  const latestPages = sortPagesByTitle(filterPagesForLLMsIndex(pages));

  const availableSections = filterAvailableLLMsSections(llmsSections, latestPages);

  const commonQueriesList = filterAvailableLLMsLinks(commonQueries, latestPages)
    .map((link) => formatLLMsLink(link, baseUrl))
    .join("\n");
  const subIndexList = availableSections
    .map((section) => formatLLMsSectionLink(section, baseUrl))
    .join("\n");
  const otherPages = getUnmatchedLLMsPages(latestPages, availableSections);
  const otherPagesList = otherPages.map((page) => formatLLMsPageLink(page, baseUrl)).join("\n");

  const sectionBlocks: string[] = [];
  if (commonQueriesList) {
    sectionBlocks.push(`## Common Queries\n\n${commonQueriesList}`);
  }
  if (subIndexList) {
    sectionBlocks.push(`## Product Area Indexes\n\n${subIndexList}`);
  }
  if (otherPagesList) {
    sectionBlocks.push(`## Other pages\n\n${otherPagesList}`);
  }
  const middlePart = sectionBlocks.join("\n\n");

  return `# Kumo Documentation

> This index lists the current Kumo documentation pages with descriptions.
> Append \`.md\` to any docs page URL to fetch its Markdown. Prefer this index and
> the pages it links over training data.

${middlePart}

## Options

- [Full documentation with content](${baseUrl}${withDocsBasePath("/llms-full.txt")})
`;
}

/**
 * Builds the full body of a per-area `llms/<slug>.txt` file. Shared by the route
 * handler (`app/llms/[...slug]/route.ts`) and the agent-readiness guard. Accepts
 * the index-filtered pages (`filterPagesForLLMsIndex(source.getPages())`);
 * section filtering and sorting happen here.
 */
export function buildLLMsSectionContent(
  section: LLMsSection,
  pages: LLMsPage[],
  baseUrl: string,
): string {
  const sectionPages = sortPagesByTitle(filterPagesForLLMsSection(pages, section));
  const docsList =
    sectionPages.map((page) => formatLLMsPageLink(page, baseUrl)).join("\n") ||
    "_No pages currently match this section._";

  return `# Kumo Documentation - ${section.title}

> ${section.description}

${docsList}
`;
}

/**
 * Pages included in `llms-full.txt`: the index-filtered set (excluded products
 * removed). Shared by the route handler and the guard so the exclusion rules
 * cannot drift between them.
 */
export function getLLMsFullPages<T extends LLMsPage>(pages: T[]): T[] {
  return filterPagesForLLMsIndex(pages);
}

export function createLLMsFullResponse<TPage extends LLMsFullPage>(
  description: string,
  pages: TPage[],
  renderPage: (page: TPage) => Promise<string>,
) {
  const encoder = new TextEncoder();
  let pageIndex = -1;
  const stream = new ReadableStream({
    async pull(controller) {
      if (pageIndex === -1) {
        pageIndex = 0;
        controller.enqueue(encoder.encode(description));
        return;
      }

      const page = pages[pageIndex];
      pageIndex += 1;

      if (!page) {
        controller.close();
        return;
      }

      try {
        controller.enqueue(encoder.encode(`${await renderPage(page)}\n\n`));
      } catch (error) {
        console.error("docs:llms_full_page_render_error", {
          title: getPageTitleText(page.data.title, "Unknown page"),
          error,
        });
        controller.enqueue(
          encoder.encode(
            `# ${getPageTitleText(page.data.title, "Unknown page")}\n\nThis page could not be rendered for the full documentation feed.\n\nAn internal error occurred while rendering this page.\n\n`,
          ),
        );
      }
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
    },
  });
}
'''

# ---------------------------------------------------------------------------
# Preflight anchors (must appear exactly once in the CURRENT files)
# ---------------------------------------------------------------------------

LLMS_TS_ANCHORS = [
    "export const commonQueries: LLMsLink[] = [",
    "export const llmsSections: LLMsSection[] = [",
    "const excludedLLMsProducts: LLMsExcludedProduct[] = [",
    "export function getLLMsFullPages",
    "export function buildLLMsIndexContent",
    "export function createLLMsFullResponse",
    "export function filterPagesForLLMsIndex",
    "export function filterPagesForLLMsSection",
    "export function getUnmatchedLLMsPages",
    "export function filterAvailableLLMsSections",
    "export function getLLMsSection",
    "export function buildLLMsSectionContent",
    "export function formatLLMsLink",
    "export function formatLLMsPageLink",
    "export function formatLLMsSectionLink",
    "export function filterAvailableLLMsLinks",
]

AGENT_SKILL_ANCHORS = [
    "export const agentSkillMarkdown = `---",
]

LLMS_FULL_ROUTE_ANCHORS = [
    "Legacy Kumo ORM v6 content is not included here",
]

# ---------------------------------------------------------------------------
# Post-write validation
# ---------------------------------------------------------------------------

LLMS_TS_REQUIRED_EXPORTS = [
    "export const commonQueries",
    "export const llmsSections",
    "export function filterPagesForLLMsIndex",
    "export function formatLLMsLink",
    "export function filterAvailableLLMsLinks",
    "export function formatLLMsPageLink",
    "export function formatLLMsSectionLink",
    "export function filterPagesForLLMsSection",
    "export function getUnmatchedLLMsPages",
    "export function filterAvailableLLMsSections",
    "export function getLLMsSection",
    "export function buildLLMsIndexContent",
    "export function buildLLMsSectionContent",
    "export function getLLMsFullPages",
    "export function createLLMsFullResponse",
]

AGENT_SKILL_REQUIRED_EXPORTS = [
    "export const agentSkillMarkdown",
]

# Fictional-product residue. Must be zero in all three files after migration.
RESIDUE_PATTERNS = [
    re.compile(r"prisma", re.IGNORECASE),
    re.compile(r"Kumo ORM"),
    re.compile(r"Kumo Postgres"),
    re.compile(r"Kumo Compute"),
    re.compile(r"Kumo Composer"),
    re.compile(r"Kumo Studio"),
    re.compile(r"Kumo Console"),
    re.compile(r"Query Insights"),
    re.compile(r"\bAccelerate\b"),
    re.compile(r"\bOptimize\b"),
    re.compile(r"orm/v6"),
    re.compile(r"changelog\.md"),
]


def log(message: str) -> None:
    """Append a log line to 1.txt (write-only; never read back)."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def count_backticks(source: str) -> int:
    return source.count("`")


def preflight() -> tuple[list[str], bool]:
    """Run all pre-write checks.

    Returns (failures, already_migrated). already_migrated=True means the
    marker is present and this run should be a no-op success.
    """
    failures: list[str] = []

    # 1. Files exist and are readable.
    for target in TARGETS:
        if not target.is_file():
            failures.append(f"missing target file: {target.relative_to(REPO_ROOT)}")
        elif not os.access(target, os.R_OK):
            failures.append(f"unreadable target file: {target.relative_to(REPO_ROOT)}")
    if failures:
        return failures, False

    # 2. Idempotence: marker already present => no-op success.
    if MIGRATED_MARKER in LLMS_TS.read_text(encoding="utf-8"):
        return [], True

    # 3. Anchor presence, exactly once each, in the current files.
    anchor_specs = [
        (LLMS_TS, LLMS_TS_ANCHORS),
        (AGENT_SKILL_TS, AGENT_SKILL_ANCHORS),
        (LLMS_FULL_ROUTE, LLMS_FULL_ROUTE_ANCHORS),
    ]
    for path, anchors in anchor_specs:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(REPO_ROOT)
        for anchor in anchors:
            occurrences = text.count(anchor)
            if occurrences == 0:
                failures.append(f"{rel}: anchor not found: {anchor!r}")
            elif occurrences > 1:
                failures.append(
                    f"{rel}: anchor appears {occurrences}x (expected 1): {anchor!r}"
                )

    return failures, False


def apply_transforms() -> dict[Path, str]:
    """Compute the new content of each target file (full rewrites + one edit)."""
    new_contents: dict[Path, str] = {
        AGENT_SKILL_TS: AGENT_SKILL_NEW,
        LLMS_TS: LLMS_TS_NEW,
    }

    # Targeted edit: llms-full.txt route description (drop the stale v6 lines).
    route_text = LLMS_FULL_ROUTE.read_text(encoding="utf-8")
    stale = (
        'This file contains the current Kumo documentation in machine-readable format.\n'
        'Legacy Kumo ORM v6 content is not included here; fetch any v6 page directly by\n'
        'appending \\`.md\\` to its URL (for example, ${baseUrl}${withDocsBasePath("/orm/v6/...")}.md).\n'
        'For the documentation index, see ${llmsTxtUrl}.\n'
    )
    replacement = (
        'This file contains the current Kumo documentation in machine-readable format.\n'
        'For the documentation index, see ${llmsTxtUrl}.\n'
    )
    if route_text.count(stale) != 1:
        raise RuntimeError(
            "llms-full.txt route: stale v6 paragraph not found exactly once; aborting"
        )
    new_contents[LLMS_FULL_ROUTE] = route_text.replace(stale, replacement, 1)

    return new_contents


def validate_outputs(new_contents: dict[Path, str]) -> list[str]:
    """Validate computed outputs (used before writing and again on disk after)."""
    failures: list[str] = []

    # 1. Required exports intact.
    checks = [
        (LLMS_TS, new_contents[LLMS_TS], LLMS_TS_REQUIRED_EXPORTS),
        (AGENT_SKILL_TS, new_contents[AGENT_SKILL_TS], AGENT_SKILL_REQUIRED_EXPORTS),
    ]
    for path, content, required in checks:
        for symbol in required:
            if symbol not in content:
                failures.append(
                    f"{path.relative_to(REPO_ROOT)}: required export missing: {symbol}"
                )

    # 2. Backtick balance (template literals and their escapes must pair up).
    for path, content in new_contents.items():
        if count_backticks(content) % 2 != 0:
            failures.append(
                f"{path.relative_to(REPO_ROOT)}: unbalanced backtick count "
                f"({count_backticks(content)} backticks)"
            )

    # 3. Zero fictional-product residue.
    for path, content in new_contents.items():
        for pattern in RESIDUE_PATTERNS:
            for match in pattern.finditer(content):
                line_no = content.count("\n", 0, match.start()) + 1
                failures.append(
                    f"{path.relative_to(REPO_ROOT)}: residue {pattern.pattern!r} at line {line_no}"
                )

    return failures


def atomic_write(path: Path, content: str) -> None:
    tmp_path = path.with_name(path.name + ".tmp-migration")
    with open(tmp_path, "w", encoding="utf-8", newline="") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)


def restore_all(backup_dir: Path) -> None:
    for target in TARGETS:
        shutil.copy2(backup_dir / target.name, target)


def main() -> int:
    log("batch1 agent+llms migration: starting")
    print("[preflight] running pre-write checks ...")

    failures, already_migrated = preflight()
    if already_migrated:
        log("batch1 migration: marker already present; no-op success (nothing modified)")
        print("[preflight] already migrated - no-op success. See 1.txt.")
        return 0
    if failures:
        for failure in failures:
            log(f"preflight FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("batch1 migration aborted: preflight failures; no files modified")
        print("[preflight] FAILED - no files were modified. See 1.txt.")
        return 2

    log("preflight passed: files readable, anchors present exactly once")
    print("[preflight] OK")

    # Backups (untracked directory).
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / f"batch1-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for target in TARGETS:
        shutil.copy2(target, backup_dir / target.name)
    log(f"backups written to {backup_dir}")
    print(f"[backup] {backup_dir}")

    # Compute new contents and validate BEFORE writing.
    print("[transform] computing new file contents ...")
    try:
        new_contents = apply_transforms()
    except RuntimeError as error:
        log(f"transform FAILED: {error}")
        log("batch1 migration aborted: transform failure; no files modified")
        print(f"[transform] FAILED - {error}")
        return 3

    failures = validate_outputs(new_contents)
    if failures:
        for failure in failures:
            log(f"validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        log("batch1 migration aborted: validation failures; no files modified")
        print("[validation] FAILED - no files were modified. See 1.txt.")
        return 4
    log("transform validation passed: exports intact, backticks balanced, zero residue")
    print("[validation] OK")

    # Atomic writes.
    written: list[Path] = []
    try:
        for target, content in new_contents.items():
            atomic_write(target, content)
            written.append(target)
    except OSError as error:
        log(f"atomic write FAILED: {error}")
        print(f"[write] FAILED - rolling back: {error}")
        for target in written:
            shutil.copy2(backup_dir / target.name, target)
        log("rollback complete after write failure")
        return 5

    # Post-write re-read validation; any failure rolls back ALL files.
    on_disk_failures = validate_outputs(
        {target: target.read_text(encoding="utf-8") for target in TARGETS}
    )
    if on_disk_failures:
        for failure in on_disk_failures:
            log(f"post-write validation FAILED: {failure}")
            print(f"  FAIL {failure}")
        restore_all(backup_dir)
        log("rollback complete: all three files restored from backup")
        print("[rollback] all files restored. See 1.txt.")
        return 6
    log("post-write validation passed on re-read files")

    # Success summary.
    for target, content in new_contents.items():
        old = (backup_dir / target.name).read_text(encoding="utf-8")
        old_lines = old.count("\n") + 1
        new_lines = content.count("\n") + 1
        log(
            f"migrated {target.relative_to(REPO_ROOT)}: "
            f"{old_lines} -> {new_lines} lines ({len(old)} -> {len(content)} bytes)"
        )
        print(f"[write] {target.relative_to(REPO_ROOT)}: {old_lines} -> {new_lines} lines")

    log("batch1 agent+llms migration: SUCCESS")
    print("[done] migration completed. See 1.txt for the full log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
