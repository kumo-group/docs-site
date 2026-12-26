#!/usr/bin/env python3

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "next.config.mjs"

OLD_IMPORT = 'import { securityHeaders } from "../../packages/ui/security-headers.mjs";\n'

NEW_SECURITY_HEADERS = '''// Security headers owned by this application. The old shared workspace CSP
// included services that are not necessarily used by this docs site; keep the
// broadly applicable protections here and add a site-specific CSP separately
// once all script, frame, image, font, and connect origins have been audited.
const securityHeaders = [
  { key: "X-Frame-Options", value: "SAMEORIGIN" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  {
    key: "Strict-Transport-Security",
    value: "max-age=63072000; includeSubDomains; preload",
  },
];

'''

ANCHOR = "const llmsTxtHeader = {\n"


def main():
    if not CONFIG.is_file():
        print(f"ERROR: missing {CONFIG}")
        return 1

    content = CONFIG.read_text(encoding="utf-8")

    if OLD_IMPORT not in content:
        print("ERROR: expected old security-headers import not found")
        return 1

    if "const securityHeaders = [" in content:
        print("ERROR: local securityHeaders already exists; refusing duplicate insertion")
        return 1

    if ANCHOR not in content:
        print("ERROR: insertion point not found")
        return 1

    updated = content.replace(OLD_IMPORT, "", 1)
    updated = updated.replace(ANCHOR, NEW_SECURITY_HEADERS + ANCHOR, 1)

    backup = CONFIG.with_suffix(".mjs.bak")
    if backup.exists():
        print(f"ERROR: backup already exists: {backup}")
        return 1

    backup.write_text(content, encoding="utf-8")
    CONFIG.write_text(updated, encoding="utf-8")

    print("Updated next.config.mjs")
    print(f"Backup: {backup}")
    print("Removed the external security-headers import.")
    print("Added application-owned security headers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
