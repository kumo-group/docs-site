# Kumo Documentation

The Kumo documentation application is an independently maintained and independently deployed Next.js application.

Its public entry points are:

- **Developer site:** https://dev.kumose.cc
- **Documentation:** https://dev.kumose.cc/docs

The developer site proxies `/docs` to this application. The application maintains its own repository, dependencies, build process, and deployment lifecycle.

## Requirements

- Node.js compatible with the versions required by the dependencies.
- pnpm.

The repository does not currently pin a Node.js version in `package.json`. Use the Node.js version selected by the deployment environment and CI.

## Getting started

Install dependencies:

```bash
pnpm install
```

Start the development server:

```bash
pnpm dev
```

Open http://localhost:3001/docs.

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
| `/docs/*` | Docs application |
| `/docs-static/*` | Docs application's static assets |

The `/docs-static` route is intentional in the current deployment configuration. Do not remove or change it without updating and verifying the developer site's reverse-proxy configuration.

The application uses the developer site's origin for absolute metadata URLs.

Production deployments should set:

```env
NEXT_PUBLIC_SITE_ORIGIN=https://dev.kumose.cc
```

`NEXT_PUBLIC_SITE_ORIGIN` must contain the origin only. Do not include `/docs`; the application's `basePath` helpers add that prefix where required.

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

The application compiles and serves this local content through the existing Fumadocs MDX pipeline. Building the application does not require fetching other documentation repositories.

Sidebar structure and folder metadata are defined by `meta.json` files alongside the MDX content. Application-level sidebar section configuration is maintained separately in `src/lib/sidebar-sections.tsx`.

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

The `check` command runs formatting, lint fixes, and tests. It modifies files through its formatter and linter, so inspect the working tree before using it.

## Shared packages

The application consumes published packages:

- `@kumo-group/docs-ui`
- `@kumo-group/eclipse`

Changes to those packages should be released and consumed through their package versions rather than relying on the former monorepo workspace layout.

## Repository boundaries

This repository owns the Docs application and its local documentation content.

The developer site owns the public site shell and the `/docs` reverse-proxy integration. The main Kumo site owns the overall Kumo website identity.

Future aggregation of documentation from other project repositories is a separate phase. It is not a prerequisite for building this repository.