
#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "next.config.mjs"

if not TARGET.exists():
    sys.exit("ERROR: next.config.mjs not found")

content = TARGET.read_text(encoding="utf-8")

replacements = [
    (
        '''import {
  composerBuild,
  composerNextConfig,
  composerPublicDocumentHeaders,
} from "../../composer/next-config.mjs";
import { fileURLToPath } from "node:url";
''',
        "",
    ),
    (
        "  ...composerNextConfig,\n",
        "",
    ),
    (
        '''  ...(composerBuild
    ? {
        cacheHandler: fileURLToPath(new URL("../../composer/next-cache.cjs", import.meta.url)),
        images: { customCacheHandler: true },
      }
    : {}),
''',
        "",
    ),
    (
        "    ...composerNextConfig.experimental,\n",
        "",
    ),
    (
        "headers: [...docsRootMarkdownHeaders, ...composerPublicDocumentHeaders]",
        "headers: docsRootMarkdownHeaders",
    ),
    (
        "headers: [...docsMarkdownHeaders, ...composerPublicDocumentHeaders]",
        "headers: docsMarkdownHeaders",
    ),
]

for old, new in replacements:
    count = content.count(old)
    if count != 1:
        sys.exit(
            f"ERROR: expected exactly one occurrence, found {count}:\n{old}"
        )
    content = content.replace(old, new, 1)

TARGET.write_text(content, encoding="utf-8")
print("Removed Composer configuration from next.config.mjs")
