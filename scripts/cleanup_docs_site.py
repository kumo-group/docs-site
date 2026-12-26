
#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
BACKUP = ROOT / ".migration-backup" / (
    "docs-site-cleanup-" + datetime.now().strftime("%Y%m%d-%H%M%S")
)

def log(message: str) -> None:
    line = f"[docs-site-cleanup] {message}"
    print(line)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")

def read(path: str) -> str:
    target = ROOT / path
    if not target.is_file():
        raise RuntimeError(f"Required file not found: {path}")
    return target.read_text(encoding="utf-8")

def replace_once(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one occurrence, found {count}"
        )
    return content.replace(old, new, 1)

def replace_all(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count == 0:
        raise RuntimeError(f"{label}: expected at least one occurrence")
    return content.replace(old, new)

def build_changes() -> dict[str, str]:
    changes: dict[str, str] = {}

    # ------------------------------------------------------------------
    # 1. Site origin
    # ------------------------------------------------------------------
    path = "src/lib/urls.ts"
    content = read(path)

    content = replace_once(
        content,
        '''/**
 * Returns the base URL for the site (e.g. https://www.prisma.io).
 * Used for canonical URLs, OpenGraph, and sitemaps.
 */
export function getBaseUrl(): string {
  return (
    process.env.NEXT_PUBLIC_PRISMA_URL ??
    // Production builds must never fall through to the deployment hostname:
    // canonicals, sitemap <loc>s, and JSON-LD @ids would silently point at a
    // Vercel host. Same guard as apps/site.
    (process.env.NODE_ENV === "production" ? "https://www.prisma.io" : null) ??
    (process.env.VERCEL_URL ? `https://${process.env.VERCEL_URL}` : null) ??
    // PORT covers local runs on a non-default port; when Next auto-increments
    // past a busy 3001 no env var records it, so links may still say 3001.
    `http://localhost:${process.env.PORT ?? "3001"}`
  );
}''',
        '''/**
 * Returns the public origin of the developer site.
 *
 * Docs is independently deployed and mounted at /docs by the developer site.
 * Keep the origin separate from the docs basePath; withDocsBasePath() owns
 * the /docs prefix.
 */
export function getBaseUrl(): string {
  return (
    process.env.NEXT_PUBLIC_SITE_ORIGIN ??
    (process.env.NODE_ENV === "production" ? "https://dev.kumose.cc" : null) ??
    (process.env.VERCEL_URL ? `https://${process.env.VERCEL_URL}` : null) ??
    `http://localhost:${process.env.PORT ?? "3001"}`
  );
}''',
        "urls.ts getBaseUrl",
    )
    changes[path] = content

    # ------------------------------------------------------------------
    # 2. Layout metadata, JSON-LD and llms.txt directive
    # ------------------------------------------------------------------
    path = "src/app/layout.tsx"
    content = read(path)

    content = replace_once(
        content,
        'import { getBaseUrl } from "@/lib/urls";',
        'import { getBaseUrl, withDocsBasePath } from "@/lib/urls";',
        "layout URL imports",
    )

    content = replace_once(
        content,
        '''export default function Layout({ children }: { children: ReactNode }) {
  // Preload the same URL as the Unicode-ranged CSS face, without a second''',
        '''export default function Layout({ children }: { children: ReactNode }) {
  const docsUrl = new URL(withDocsBasePath("/"), getBaseUrl()).toString();
  const llmsTxtUrl = new URL(withDocsBasePath("/llms.txt"), getBaseUrl()).toString();

  // Preload the same URL as the Unicode-ranged CSS face, without a second''',
        "layout URL initialization",
    )

    content = replace_once(
        content,
        '''            // Docs is a section of prisma.io, not a site of its own. Declaring
            // a second WebSite here gave Google a competing candidate for the
            // site name, so this points at the canonical one in apps/site
            // instead. (The SearchAction it used to carry drove the sitelinks
            // search box, which Google retired.)
            __html: JSON.stringify({
              "@context": "https://schema.org",
              "@type": "CollectionPage",
              name: "Kumo Documentation",
              url: "https://www.prisma.io/docs",
              // @ids must match the nodes apps/site emits verbatim, which build
              // off an origin with no trailing slash.
              isPartOf: { "@id": "https://www.prisma.io#website" },
              publisher: { "@id": "https://www.prisma.io#organization" },
            }),''',
        '''            // Docs is an independently deployed documentation application,
            // but its public URL is a section of the Kumo developer site.
            // Keep the parent Website and publisher relationships explicit;
            // do not declare Docs as a competing top-level Website.
            __html: JSON.stringify({
              "@context": "https://schema.org",
              "@type": "CollectionPage",
              name: "Kumo Documentation",
              url: docsUrl,
              isPartOf: {
                "@type": "WebSite",
                url: getBaseUrl(),
              },
              publisher: {
                "@type": "Organization",
                url: "https://kumose.cc",
              },
            }),''',
        "layout JSON-LD",
    )

    content = replace_once(
        content,
        '''          <a href="https://www.prisma.io/docs/llms.txt" tabIndex={-1}>
            https://www.prisma.io/docs/llms.txt
          </a>''',
        '''          <a href={llmsTxtUrl} tabIndex={-1}>
            {llmsTxtUrl}
          </a>''',
        "layout llms.txt directive",
    )

    content = replace_once(
        content,
        'id="prisma-8-docs"',
        'id="kumo-orm-8-docs"',
        "layout banner id",
    )
    content = replace_all(
        content,
        "prisma-next-banner",
        "kumo-next-banner",
        "layout banner classes",
    )

    changes[path] = content

    # ------------------------------------------------------------------
    # 3. Edit on GitHub
    # ------------------------------------------------------------------
    path = "src/app/(docs)/(default)/[[...slug]]/page.tsx"
    content = read(path)

    content = replace_once(
        content,
        'href={`https://github.com/prisma/docs/edit/main/apps/docs/content/docs/${page.path}`}',
        'href={`https://github.com/kumo-group/docs-site/edit/master/content/docs/${page.path}`}',
        "EditOnGitHub URL",
    )
    changes[path] = content

    # ------------------------------------------------------------------
    # 4. Banner CSS
    # ------------------------------------------------------------------
    path = "src/app/global.css"
    content = read(path)
    content = replace_all(
        content,
        "prisma-next-banner",
        "kumo-next-banner",
        "global.css banner classes",
    )
    changes[path] = content

    # ------------------------------------------------------------------
    # 5. Deployment-origin robots endpoint
    # ------------------------------------------------------------------
    path = "src/app/robots-origin.txt/route.ts"
    content = read(path)

    expected = '''// Served at docs.prisma.io/robots.txt via the basePath-free rewrite in
// next.config.mjs. The docs origin host duplicates every page on
// www.prisma.io (the canonical host the multi-zone setup serves), and Google
// has indexed origin-host URLs in the past, so direct crawling of this host
// is blocked entirely. Requests proxied from www.prisma.io never hit this
// route: www's robots.txt is served by apps/site.'''

    replacement = '''// This endpoint is used only for direct requests to the independently
// deployed Docs application's origin. The public application is mounted at
// /docs on dev.kumose.cc; the developer site's own /robots.txt belongs to
// that site and must not be replaced by this application.
//
// Keep the deployment origin out of search results so it cannot compete with
// the public /docs URLs. The basePath-free redirect in next.config.mjs sends
// direct origin requests here. Requests through the developer site's /docs
// proxy use the normal robots.ts route instead.'''

    content = replace_once(
        content,
        expected,
        replacement,
        "robots-origin comments",
    )
    changes[path] = content

    # ------------------------------------------------------------------
    # 6. next.config.mjs robots comments
    # ------------------------------------------------------------------
    path = "next.config.mjs"
    content = read(path)

    content = replace_once(
        content,
        '''      // Direct hits on the docs origin host (docs.prisma.io/robots.txt) get a
      // disallow-all robots.txt so the duplicate host is not crawled. Google
      // follows robots.txt redirects and treats the target as this host's
      // robots file. A basePath-free rewrite is not allowed for internal
      // destinations, hence the redirect. The canonical
      // www.prisma.io/robots.txt is served by apps/site and never reaches
      // this app.''',
        '''      // Direct hits on this independently deployed application's origin
      // receive a disallow-all robots.txt so the deployment hostname cannot
      // compete with the public /docs URLs. The developer site's root
      // /robots.txt is owned by that site and never reaches this app.
      // A basePath-free rewrite is not suitable for this internal destination,
      // hence the redirect to the app's robots-origin.txt route.''',
        "next.config robots comments",
    )
    changes[path] = content

    # ------------------------------------------------------------------
    # 7. README: standalone repository documentation
    # ------------------------------------------------------------------
    path = "README.md"
    changes[path] = '''# Kumo Documentation

The Kumo documentation application is an independently maintained and
independently deployed Next.js application.

Its public entry point is:

- Developer site: <https://dev.kumose.cc>
- Documentation: <https://dev.kumose.cc/docs>

The developer site proxies `/docs` to this application. The application
keeps its own repository, dependencies, build and deployment lifecycle.

## Requirements

- Node.js compatible with the versions required by the dependencies.
- pnpm.

The repository does not currently pin a Node.js version in `package.json`.
Use the Node.js version selected by the deployment environment and CI.

## Getting started

Install dependencies:

```bash
pnpm install
```

Start the development server:

```bash
pnpm dev
```

Open <http://localhost:3001/docs>.

Build the application:

```bash
pnpm build
```

Run the production server locally:

```bash
pnpm start
```

The production server listens on port `3001`.

## URL and deployment model

The application is mounted under `/docs` on the developer site.

The relevant Next.js configuration is:

```js
basePath: "/docs",
assetPrefix: "/docs-static",
```

The public routing layer must forward both paths to this application:

| Public path | Destination |
| --- | --- |
| `/docs/**` | Docs application |
| `/docs-static/**` | Docs application's static assets |

The `/docs-static` route is intentional in the current deployment
configuration. Do not remove or change it without updating and verifying
the developer site's reverse-proxy configuration.

The application uses the developer site's origin for absolute metadata URLs.
Production deployments should set:

```env
NEXT_PUBLIC_SITE_ORIGIN=https://dev.kumose.cc
```

`NEXT_PUBLIC_SITE_ORIGIN` is the origin only. Do not include `/docs`; the
application's `basePath` helpers add that prefix where required.

For local development, the default origin is `http://localhost:3001`.

## Documentation content

The first-stage content source is local:

```text
content/docs/
```

Fumadocs configuration is defined in:

```text
source.config.ts
```

The application compiles and serves this local content through the existing
Fumadocs MDX pipeline. Building the application does not require fetching
other documentation repositories.

Sidebar structure and folder metadata are defined by `meta.json` files
alongside the MDX content.

## Useful commands

| Command | Purpose |
| --- | --- |
| `pnpm dev` | Start the development server |
| `pnpm build` | Generate last-modified metadata and build Next.js |
| `pnpm start` | Start the production server on port 3001 |
| `pnpm test` | Run the Node.js test suite |
| `pnpm types:check` | Generate Fumadocs/Next types and run TypeScript |
| `pnpm lint:links` | Check documentation links |
| `pnpm lint:agent-ready` | Check AI-agent readiness |
| `pnpm lint:external-links` | Check external links |
| `pnpm lint:images` | Check documentation images |
| `pnpm lint:code` | Check code blocks |
| `pnpm lint:versions` | Check versioned documentation |
| `pnpm lint:spellcheck` | Spell-check MDX and JSON content |
| `pnpm audit:redirects` | Audit redirect configuration |
| `pnpm redirects:md:check` | Check Markdown redirect synchronization |

The `check` command runs formatting, lint fixes and tests. It modifies files
through its formatter and linter, so inspect the working tree before using it.

## Shared packages

The application consumes published packages:

- `@kumo-group/docs-ui`
- `@kumo-group/eclipse`

Changes to those packages should be released and consumed through their
package versions rather than relying on the former monorepo workspace layout.

## Repository boundaries

This repository owns the Docs application and its local documentation content.

The developer site owns the public site shell and the `/docs` reverse-proxy
integration. The main Kumo site owns the overall Kumo website identity.

Future aggregation of documentation from other project repositories is a
separate phase. It is not a prerequisite for building this repository.
'''

    return changes


def main() -> int:
    log("Starting preflight")

    try:
        changes = build_changes()
    except Exception as exc:
        log(f"PRECHECK FAILED: {exc}")
        return 1

    # Ensure every changed file is still readable and create backups before
    # writing any file.
    for relative in changes:
        target = ROOT / relative
        if not target.is_file():
            log(f"PRECHECK FAILED: missing {relative}")
            return 1

    try:
        BACKUP.mkdir(parents=True, exist_ok=False)
        for relative in changes:
            source = ROOT / relative
            destination = BACKUP / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    except Exception as exc:
        log(f"BACKUP FAILED: {exc}")
        return 1

    log(f"Backup created: {BACKUP.relative_to(ROOT)}")

    written: list[str] = []
    try:
        for relative, content in changes.items():
            target = ROOT / relative
            target.write_text(content, encoding="utf-8")
            written.append(relative)
            log(f"UPDATED {relative}")
    except Exception as exc:
        log(f"WRITE FAILED: {exc}; rolling back")
        for relative in reversed(written):
            shutil.copy2(BACKUP / relative, ROOT / relative)
            log(f"ROLLED BACK {relative}")
        return 1

    log(f"Completed: {len(written)} files updated")
    log("Backup retained; no build or test commands were run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
