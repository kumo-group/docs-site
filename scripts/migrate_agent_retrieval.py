
#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

originals: dict[Path, bytes] = {}
updates: dict[Path, bytes | None] = {}
messages: list[str] = []


def log(message: str) -> None:
    print(message)
    messages.append(message)


def read(path: str) -> str | None:
    target = ROOT / path

    if target in updates:
        value = updates[target]
        return value.decode("utf-8") if value is not None else None

    if not target.is_file():
        log(f"SKIP missing: {path}")
        return None

    raw = target.read_bytes()
    originals[target] = raw
    return raw.decode("utf-8")


def patch(path: str, old: str, new: str, label: str) -> None:
    content = read(path)
    if content is None:
        return

    if old not in content:
        if new in content:
            log(f"SKIP already migrated: {label}")
        else:
            log(f"SKIP source differs: {label}")
        return

    count = content.count(old)
    updates[ROOT / path] = content.replace(old, new).encode("utf-8")
    log(f"PATCH {path}: {label} ({count})")


def delete(path: str) -> None:
    target = ROOT / path
    content = read(path)

    if content is None:
        return

    updates[target] = None
    log(f"DELETE {path}")


def atomic_write(path: Path, content: bytes) -> None:
    fd, name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    temp = Path(name)

    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())

        os.chmod(temp, path.stat().st_mode)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def apply() -> None:
    log("===== Agent Retrieval migration =====")
    log(f"Repository: {ROOT}")
    log("")

    # Remove Retrieval from the LLM index.
    patch(
        "src/lib/llms.ts",
        'import { buildAgentRetrievalSection } from "./agent-retrieval";\n',
        "",
        "Remove retrieval import",
    )
    patch(
        "src/lib/llms.ts",
        "${buildAgentRetrievalSection()}\n\n",
        "",
        "Remove hosted retrieval section",
    )

    # Markdown pages retain the local llms.txt and .md instructions.
    patch(
        "src/lib/get-llm-text.ts",
        'import { AGENT_RETRIEVAL_MARKDOWN_NOTE } from "@/lib/agent-retrieval";\n',
        "",
        "Remove retrieval import",
    )
    patch(
        "src/lib/get-llm-text.ts",
        '  const directive = `> For the complete Kumo documentation index, see [llms.txt](${llmsTxtUrl}). A markdown version of any docs page is available by appending \\`.md\\` to its URL. ${AGENT_RETRIEVAL_MARKDOWN_NOTE}`;',
        '  const directive = `> For the complete Kumo documentation index, see [llms.txt](${llmsTxtUrl}). A markdown version of any docs page is available by appending \\`.md\\` to its URL.`;',
        "Remove hosted retrieval note",
    )

    # Keep the hidden llms.txt directive in the HTML layout.
    patch(
        "src/app/layout.tsx",
        '''import {
  AGENT_RETRIEVAL_NOTE_LEAD,
  AGENT_RETRIEVAL_NOTE_REST,
  AGENT_RETRIEVAL_REQUEST,
} from "@/lib/agent-retrieval";
''',
        "",
        "Remove retrieval imports from layout",
    )
    patch(
        "src/app/layout.tsx",
        '''            The last sentence advertises the retrieval endpoint (see
            lib/agent-retrieval.ts). It is text, not a link, so crawlers do not
            follow it, and React escapes the <question> placeholder, which
            would otherwise parse as an element and vanish. data-nosnippet
            keeps the note out of search-result snippets. */}''',
        '''            The directive links to llms.txt and the Markdown version of each
            page. data-nosnippet keeps it out of search-result snippets. */}''',
        "Remove retrieval-specific layout comment",
    )
    patch(
        "src/app/layout.tsx",
        '''          {". A markdown version of every docs page is available by appending "}
          <code>.md</code> to its URL. {AGENT_RETRIEVAL_NOTE_LEAD}{" "}
          <code>{AGENT_RETRIEVAL_REQUEST}</code>
          {AGENT_RETRIEVAL_NOTE_REST}''',
        '''          {". A markdown version of every docs page is available by appending "}
          <code>.md</code> to its URL.''',
        "Remove retrieval endpoint from hidden directive",
    )

    # Rename internal agent-Markdown headers.
    patch(
        "src/proxy.ts",
        "x-prisma-agent-markdown-path",
        "x-kumo-agent-markdown-path",
        "Rename agent Markdown path header",
    )
    patch(
        "src/proxy.ts",
        "x-prisma-agent-markdown",
        "x-kumo-agent-markdown",
        "Rename agent Markdown signal header",
    )

    # Remove comments referring to the former monorepo location.
    patch(
        "src/lib/agent-markdown.ts",
        "Same list as apps/site/src/lib/agent-markdown.ts, which names the source pages; keep the\n * two in step.",
        "The matcher in src/proxy.ts must remain synchronized with this list.",
        "Remove old monorepo source reference",
    )
    patch(
        "src/lib/agent-markdown.ts",
        "Same value as apps/site/src/lib/agent-markdown.ts.",
        "",
        "Remove old monorepo Vary reference",
    )

    # The endpoint and its tests no longer describe a supported Kumo feature.
    delete("src/lib/agent-retrieval.ts")
    delete("src/lib/agent-retrieval.test.ts")

    log("")
    log("===== Preflight complete =====")

    changed = {
        path: content
        for path, content in updates.items()
        if content != originals.get(path)
    }

    if not changed:
        log("No changes required.")
        return

    written: list[Path] = []

    try:
        for path, content in changed.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, content)

            written.append(path)
            log(f"WRITE {path.relative_to(ROOT)}")

    except Exception as error:
        log(f"ERROR: {error}")
        log("Rolling back...")

        for path in reversed(written):
            try:
                atomic_write(path, originals[path])
                log(f"ROLLBACK {path.relative_to(ROOT)}")
            except Exception as rollback_error:
                log(f"ROLLBACK FAILED {path}: {rollback_error}")

        raise

    log("")
    log(f"Migration complete: {len(written)} paths processed.")


if __name__ == "__main__":
    try:
        apply()
    except Exception as error:
        log(f"FAILED: {error}")
        sys.exit(1)
    finally:
        LOG.write_text("\n".join(messages) + "\n", encoding="utf-8")
