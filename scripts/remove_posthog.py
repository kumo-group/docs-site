#!/usr/bin/env python3
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def read(path):
    return path.read_text(encoding="utf-8") if path.exists() else None

def remove_import(source, pattern, label):
    return re.sub(pattern, "", source, flags=re.MULTILINE)

def transform():
    changes = {}
    deletions = []

    # instrumentation-client: remove all PostHog/acquisition/attribution
    # initialization while preserving the complete Sentry initialization.
    path = ROOT / "src/instrumentation-client.ts"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")

    marker = "Sentry.init({"
    if marker not in source:
        if "posthog" in source.lower():
            raise RuntimeError("Cannot locate Sentry.init() in instrumentation-client.ts")
        log("instrumentation-client.ts: already migrated")
    else:
        sentry_import = 'import * as Sentry from "@sentry/nextjs";'
        sentry_start = source.index(marker)
        sentry_code = source[sentry_start:]
        changes[path] = sentry_import + "\n\n" + sentry_code

    # Remove PostHog event calls from components, preserving their actions.
    path = ROOT / "src/components/getting-started.tsx"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")
    source = source.replace('import posthog from "posthog-js";\n', "")
    source, count = re.subn(
        r"^[ \t]*posthog\.capture\([^;\n]*\);\n",
        "",
        source,
        flags=re.MULTILINE,
    )
    changes[path] = source
    log(f"getting-started.tsx: removed {count} event calls")

    path = ROOT / "src/components/page-actions.tsx"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")
    source = source.replace('import posthog from "posthog-js";\n', "")
    source, count = re.subn(
        r"^[ \t]*posthog\.capture\([^;\n]*\);\n",
        "",
        source,
        flags=re.MULTILINE,
    )
    source = re.sub(
        r"\nfunction track\(tool: string\) \{\n"
        r"  posthog\.capture\([^;\n]*\);\n"
        r"\}\n",
        "\n",
        source,
    )
    source = source.replace('          onClick={() => track(item.tool)}\n', "")
    source = source.replace(
        "Only the hand-offs people use (PostHog, 30 days: Copy as\n"
        " * Markdown 683 people, ChatGPT 218, Claude 92, Cursor and Perplexity 1 each)\n"
        " * get a row; the rest sit under \"More\". Pages with an agent prompt get a\n",
        " * The most useful hand-offs get a row; the rest sit under \"More\".\n"
        " * Pages with an agent prompt get a\n",
    )
    source = source.replace(
        "      {/* Every other hand-off, one click away, so their use still shows up\n"
        "          in PostHog (each item is tracked) and can earn a row later. */}\n",
        "      {/* Every other hand-off remains available under More. */}\n",
    )
    changes[path] = source
    log(f"page-actions.tsx: removed {count} event calls and tracking callback")

    path = ROOT / "src/components/search.tsx"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")
    source = source.replace('import posthog from "posthog-js";\n', "")
    source = re.sub(
        r"\nfunction trackSearch\(query: string\) \{\n"
        r"  posthog\.capture\([^;\n]*\);\n"
        r"\}\n",
        "\n",
        source,
    )
    source = source.replace('      onStableQuery={trackSearch}\n', "")
    changes[path] = source

    path = ROOT / "src/components/ask-ai-button.tsx"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")
    source = source.replace('import posthog from "posthog-js";\n', "")
    source = source.replace(
        '      onClick={() => {\n'
        '        if (!isOpen) posthog.capture("docs:ask_ai_button");\n'
        '        setIsOpen(!isOpen);\n'
        '      }}\n',
        '      onClick={() => setIsOpen(!isOpen)}\n',
    )
    changes[path] = source

    # TOC wrapper remains, but no longer tracks Prisma quickstart sections.
    path = ROOT / "src/components/toc/tracked-wrapper.tsx"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")
    changes[path] = '''"use client";

import * as TocClerk from "./clerk";
import * as TocDefault from "./default";

export function TrackedTOCWrapper({ tocStyle = "default" }: { tocStyle?: "default" | "clerk" }) {
  const TOCComponent = tocStyle === "clerk" ? TocClerk.TOCItems : TocDefault.TOCItems;
  return <TOCComponent />;
}
'''

    # Search dialog remains functional without analytics callbacks.
    path = ROOT / "src/components/provider.tsx"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")
    source = source.replace('import { TrackingProvider } from "@/components/tracking-provider";\n', "")
    source = source.replace('import { UtmPersistence } from "@/components/utm-persistence";\n', "")
    source = source.replace("        <TrackingProvider />\n", "")
    source = source.replace("        <UtmPersistence />\n", "")
    changes[path] = source

    # 404 page remains; only its analytics-only child is removed.
    path = ROOT / "src/app/not-found.tsx"
    source = read(path)
    if source is None:
        raise RuntimeError(f"Missing required file: {path}")
    source = source.replace('import { NotFoundTracker } from "@/components/not-found-tracker";\n', "")
    source = source.replace("      <NotFoundTracker />\n", "")
    changes[path] = source

    deletions.extend([
        ROOT / "src/components/not-found-tracker.tsx",
        ROOT / "src/components/tracking-provider.tsx",
        ROOT / "src/components/utm-persistence.tsx",
    ])

    # Validate no PostHog imports/calls remain in the edited source files.
    for path, content in changes.items():
        if re.search(r'posthog-js|posthog\.|POSTHOG_API_HOST|UtmPersistence|TrackingProvider', content, re.I):
            raise RuntimeError(f"PostHog reference remains in {path.relative_to(ROOT)}")

    # Stage all changes in memory, then write. Restore originals on failure.
    originals = {p: read(p) for p in changes}
    deleted_originals = {p: read(p) for p in deletions}

    try:
        for path, content in changes.items():
            if originals[path] != content:
                path.write_text(content, encoding="utf-8")
                log(f"UPDATED {path.relative_to(ROOT)}")

        for path in deletions:
            if path.exists():
                path.unlink()
                log(f"DELETED {path.relative_to(ROOT)}")
    except Exception:
        for path, content in originals.items():
            if content is not None:
                path.write_text(content, encoding="utf-8")
        for path, content in deleted_originals.items():
            if content is not None:
                path.write_text(content, encoding="utf-8")
        raise

def main():
    LOG.write_text("", encoding="utf-8")
    try:
        transform()
        log("Source migration completed.")
        log("Next: run pnpm remove posthog-js")
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)

if __name__ == "__main__":
    main()