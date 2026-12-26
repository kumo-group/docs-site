
#!/usr/bin/env python3
from pathlib import Path
import re
import tempfile
import traceback

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def replace_once(source, old, new, name):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"{name}: expected 1 match, found {count}")
    log(f"UPDATE {name}")
    return source.replace(old, new, 1)

def replace_pattern(source, pattern, new, name):
    updated, count = re.subn(pattern, new, source, count=1, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError(f"{name}: expected 1 match, found {count}")
    log(f"UPDATE {name}")
    return updated

def write_temp(path, content):
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        delete=False,
    ) as tmp:
        tmp.write(content)
        return Path(tmp.name)

def main():
    LOG.write_text(
        "Migrate docs entrypoints and agent surfaces to Kumo Go\n"
        f"Repository: {ROOT}\n",
        encoding="utf-8",
    )

    files = {
        "llms": ROOT / "src/lib/llms.ts",
        "layout": ROOT / "src/app/layout.tsx",
        "llm_page": ROOT / "src/lib/get-llm-text.ts",
        "full_feed": ROOT / "src/app/llms-full.txt/route.ts",
        "skill": ROOT / "src/lib/agent-skill.ts",
        "getting_started": ROOT / "content/docs/(index)/getting-started.mdx",
    }

    for name, path in files.items():
        if not path.is_file():
            raise RuntimeError(f"Required file missing: {path.relative_to(ROOT)}")

    originals = {}
    temp_files = []
    deletions = [
        ROOT / "content/docs/(index)/full-stack-tutorial.mdx",
        ROOT / "src/lib/agent-retrieval.ts",
        ROOT / "src/lib/agent-retrieval.test.ts",
        ROOT / "src/lib/mcp-discovery.ts",
        ROOT / "src/app/mcp/route.ts",
        ROOT / "src/app/.well-known/mcp/route.ts",
        ROOT / "src/app/.well-known/mcp.json/route.ts",
    ]

    try:
        content = {
            name: path.read_text(encoding="utf-8")
            for name, path in files.items()
        }

        # ------------------------------------------------------------
        # 1. Rebuild the LLM index around the documentation that exists.
        # ------------------------------------------------------------
        llms = content["llms"]

        llms = replace_once(
            llms,
            'import { buildAgentRetrievalSection } from "./agent-retrieval";\n',
            "",
            "llms.ts: remove legacy retrieval import",
        )

        llms = replace_pattern(
            llms,
            r"const excludedLLMsProducts: LLMsExcludedProduct\[\] = \[.*?\n\];",
            "const excludedLLMsProducts: LLMsExcludedProduct[] = [];",
            "llms.ts: remove obsolete Prisma product exclusions",
        )

        start = llms.index("export const commonQueries: LLMsLink[] = [")
        end = llms.index("\nfunction resolveLLMsHref", start)

        replacement = '''export const commonQueries: LLMsLink[] = [
  {
    title: "Get started with Melon",
    href: "/melon/getting-started",
    description: "Install Melon and build your first application.",
  },
  {
    title: "Build your first Melon application",
    href: "/melon/getting-started/first-application",
    description: "Create an application using the Melon framework.",
  },
  {
    title: "Understand Melon modules",
    href: "/melon/modules",
    description: "Learn module structure, registration, and composition.",
  },
  {
    title: "Configure Melon routing",
    href: "/melon/routing",
    description: "Learn route registration and route groups.",
  },
  {
    title: "Understand Melon middleware",
    href: "/melon/middleware",
    description: "Learn the middleware execution model and phases.",
  },
  {
    title: "Get started with Turalyon",
    href: "/turalyon/getting-started",
    description: "Install Turalyon and create an HTTP application.",
  },
  {
    title: "Build a Turalyon application",
    href: "/turalyon/getting-started/quick-start",
    description: "Follow the Turalyon quick-start guide.",
  },
  {
    title: "Configure Turalyon routing",
    href: "/turalyon/routing",
    description: "Learn Turalyon routing and route parameters.",
  },
  {
    title: "Understand Turalyon middleware",
    href: "/turalyon/middleware",
    description: "Learn the Turalyon middleware execution model.",
  },
  {
    title: "Explore Shark documentation",
    href: "/shark",
    description: "Browse Shark guides, configuration, and API documentation.",
  },
  {
    title: "Build a Shark project",
    href: "/shark/guides/first-project",
    description: "Follow the first-project guide.",
  },
];

export const llmsSections: LLMsSection[] = [
  {
    slug: "melon",
    title: "Melon",
    description:
      "Melon application framework documentation: getting started, modules, routing, middleware, lifecycle, and API reference.",
    prefixes: ["/melon"],
  },
  {
    slug: "turalyon",
    title: "Turalyon",
    description:
      "Turalyon Go web framework documentation: getting started, routing, middleware, configuration, and API reference.",
    prefixes: ["/turalyon"],
  },
  {
    slug: "shark",
    title: "Shark",
    description:
      "Shark documentation: getting started, guides, configuration, and API reference.",
    prefixes: ["/shark"],
  },
];
'''
        llms = llms[:start] + replacement + llms[end:]

        llms = replace_once(
            llms,
            "${buildAgentRetrievalSection()}\n\n",
            "",
            "llms.ts: remove obsolete hosted retrieval section",
        )

        llms = replace_once(
            llms,
            '> the "Kumo ORM v6 (legacy)" area and are maintained for backwards compatibility only.\n',
            "",
            "llms.ts: remove obsolete ORM v6 index description",
        )

        llms = replace_once(
            llms,
            '''/**
 * Pages included in `llms-full.txt`: the index-filtered set (excluded products
 * removed) minus legacy Kumo ORM v6 pages. Shared by the route handler and the
 * guard so the exclusion rules cannot drift between them.
 */
export function getLLMsFullPages<T extends LLMsPage>(pages: T[]): T[] {
  return filterPagesForLLMsIndex(pages).filter(
    (page) => page.url !== "/orm/v6" && !page.url.startsWith("/orm/v6/"),
  );
}
''',
            '''/**
 * Pages included in `llms-full.txt`.
 * Shared by the route handler and the guard.
 */
export function getLLMsFullPages<T extends LLMsPage>(pages: T[]): T[] {
  return filterPagesForLLMsIndex(pages);
}
''',
            "llms.ts: include all current documentation in full feed",
        )

        content["llms"] = llms

        # ------------------------------------------------------------
        # 2. Remove the old Kapa retrieval advertisement from page HTML.
        # ------------------------------------------------------------
        layout = content["layout"]

        layout = replace_once(
            layout,
            '''import {
  AGENT_RETRIEVAL_NOTE_LEAD,
  AGENT_RETRIEVAL_NOTE_REST,
  AGENT_RETRIEVAL_REQUEST,
} from "@/lib/agent-retrieval";
''',
            "",
            "layout.tsx: remove retrieval imports",
        )

        layout = replace_once(
            layout,
            '''  description:
    "Documentation for Kumo ORM, Kumo Postgres, Kumo Accelerate, and the Kumo ecosystem. Build type-safe database applications with ease.",
''',
            '''  description:
    "Documentation for Kumo Go libraries and frameworks, including Melon and Turalyon.",
''',
            "layout.tsx: update site metadata",
        )

        layout = replace_once(
            layout,
            '''          {"."}
          A markdown version of every docs page is available by appending{" "}
          <code>.md</code> to its URL. {AGENT_RETRIEVAL_NOTE_LEAD}{" "}
          <code>{AGENT_RETRIEVAL_REQUEST}</code>
          {AGENT_RETRIEVAL_NOTE_REST}
''',
            '''          {"."}
          A Markdown version of every docs page is available by appending{" "}
          <code>.md</code> to its URL.
''',
            "layout.tsx: remove retrieval endpoint from hidden directive",
        )

        content["layout"] = layout

        # ------------------------------------------------------------
        # 3. Remove the retrieval endpoint from per-page Markdown.
        # ------------------------------------------------------------
        llm_page = content["llm_page"]

        llm_page = replace_once(
            llm_page,
            'import { AGENT_RETRIEVAL_MARKDOWN_NOTE } from "@/lib/agent-retrieval";\n',
            "",
            "get-llm-text.ts: remove retrieval import",
        )

        llm_page = replace_once(
            llm_page,
            '  const directive = `> For the complete Kumo documentation index, see [llms.txt](${llmsTxtUrl}). A markdown version of any docs page is available by appending \`.md\` to its URL. ${AGENT_RETRIEVAL_MARKDOWN_NOTE}`;',
            '  const directive = `> For the complete Kumo documentation index, see [llms.txt](${llmsTxtUrl}). A Markdown version of any docs page is available by appending \`.md\` to its URL.`;',
            "get-llm-text.ts: remove retrieval note",
        )

        content["llm_page"] = llm_page

        # ------------------------------------------------------------
        # 4. Remove the old ORM v6 wording from the full feed.
        # ------------------------------------------------------------
        full_feed = content["full_feed"]

        full_feed = replace_once(
            full_feed,
            '''Legacy Kumo ORM v6 content is not included here; fetch any v6 page directly by
appending \`.md\` to its URL (for example, ${baseUrl}${withDocsBasePath("/orm/v6/...")}.md).
''',
            "",
            "llms-full route: remove obsolete ORM v6 instructions",
        )

        content["full_feed"] = full_feed

        # ------------------------------------------------------------
        # 5. Replace the old Prisma/hosted-platform agent skill.
        # ------------------------------------------------------------
        content["skill"] = '''/**
 * Agent skill served by the docs app at /docs/skill.md.
 */
export const agentSkillMarkdown = `---
name: kumo-go-docs
description: Navigate and use the Kumo Go documentation for Melon, Turalyon, and other documented Kumo Go projects.
compatibility: Go projects using libraries documented by Kumo.
metadata:
  product: Kumo Go
  documentation: https://dev.kumose.cc/docs
  llms_txt: https://dev.kumose.cc/docs/llms.txt
allowed-tools:
  - Bash
  - Read
  - Edit
  - Write
---

# Kumo Go documentation

Use this skill to find and apply information from the Kumo Go documentation.

This documentation site currently covers these project areas:

- **Melon** — a Go application framework. Its documentation covers modules, routing, middleware, lifecycle, and APIs.
- **Turalyon** — a Go web framework. Its documentation covers application setup, routing, middleware, configuration, and APIs.
- **Shark** — documentation for a Kumo project module, including getting started, guides, configuration, and APIs.

## Workflow

1. Identify which documented project the user's codebase uses.
2. Read that project's getting-started guide before proposing setup or integration changes.
3. Read the relevant API and concept pages before using a package or API.
4. Follow the documented signatures and examples. Do not assume that similarly named APIs in different Kumo projects behave identically.
5. If the documentation does not describe a behavior, say that it is not covered rather than inventing an API.
6. Inspect the project's existing Go module, source files, and tests before changing code.

## Documentation endpoints

- Documentation index: https://dev.kumose.cc/docs/llms.txt
- Full documentation feed: https://dev.kumose.cc/docs/llms-full.txt
- Any documentation page can be fetched as Markdown by appending \`.md\` to its URL.

Always prefer the current documentation over assumptions based on training data.
`;
'''

        # ------------------------------------------------------------
        # 6. Replace the stale ORM getting-started page.
        # ------------------------------------------------------------
        content["getting_started"] = '''---
title: Getting started with Kumo
sidebarTitle: Getting started
description: Choose a Kumo Go project and open its getting-started guide.
url: /getting-started
metaTitle: Getting started with Kumo
metaDescription: Start exploring Kumo Go documentation for Melon, Turalyon, and Shark.
---

# Getting started with Kumo

Choose the project you want to work with, then follow its getting-started guide.

## Melon

Melon is a Go application framework for building modular services.

- [Melon documentation](/melon)
- [Installation](/melon/getting-started/installation)
- [Build your first application](/melon/getting-started/first-application)
- [Modules](/melon/modules)
- [Routing](/melon/routing)
- [Middleware](/melon/middleware)

## Turalyon

Turalyon is a Go web framework for building HTTP services.

- [Turalyon documentation](/turalyon)
- [Installation](/turalyon/getting-started/installation)
- [Quick start](/turalyon/getting-started/quick-start)
- [Routing](/turalyon/routing)
- [Middleware](/turalyon/middleware)
- [Configuration](/turalyon/configuration)

## Shark

Explore the Shark documentation and its project guides.

- [Shark documentation](/shark)
- [Installation](/shark/getting-started/installation)
- [First project](/shark/guides/first-project)
- [Configuration](/shark/configuration)
- [API reference](/shark/api)
'''

        # ------------------------------------------------------------
        # 7. Check all remaining references before changing files.
        # ------------------------------------------------------------
        forbidden_symbols = (
            "AGENT_RETRIEVAL_",
            "buildAgentRetrievalSection",
            "mcpDiscoveryDocument",
            "MCP_SERVER_URL",
            "prisma-docs-retrieval.kapa-prisma.workers.dev",
            "mcp.kumose.cc",
        )

        for path in (ROOT / "src").rglob("*"):
            if not path.is_file() or path.suffix not in (".ts", ".tsx", ".js", ".mjs"):
                continue
            if path in deletions:
                continue

            text = path.read_text(encoding="utf-8")
            for symbol in forbidden_symbols:
                if symbol in text:
                    raise RuntimeError(
                        f"Remaining obsolete symbol {symbol!r} in "
                        f"{path.relative_to(ROOT)}"
                    )

        for name in ("llms", "layout", "llm_page", "full_feed", "skill", "getting_started"):
            if not content[name].strip():
                raise RuntimeError(f"Refusing to write empty file: {name}")

        # ------------------------------------------------------------
        # 8. Atomic apply with rollback.
        # ------------------------------------------------------------
        updates = {
            files[name]: value
            for name, value in content.items()
            if value != files[name].read_text(encoding="utf-8")
        }

        touched = set(updates) | {p for p in deletions if p.exists()}
        for path in touched:
            originals[path] = path.read_bytes()

        for path, value in updates.items():
            temp_path = write_temp(path, value)
            temp_files.append(temp_path)
            temp_path.replace(path)

        for path in deletions:
            if path.exists():
                path.unlink()
                log(f"DELETE {path.relative_to(ROOT)}")
            else:
                log(f"SKIP DELETE: already absent: {path.relative_to(ROOT)}")

        log("SUCCESS: Kumo Go documentation entrypoints migrated")
        log("Changed files:")
        for path in sorted(touched):
            log(f"  {path.relative_to(ROOT)}")

    except Exception:
        log("ERROR: migration failed; rolling back")
        log(traceback.format_exc())

        for path, data in originals.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        log("ROLLBACK complete")
        raise

    finally:
        for path in temp_files:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
