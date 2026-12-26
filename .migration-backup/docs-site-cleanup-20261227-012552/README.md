
# Kumo Documentation

Kumo Documentation is a standalone documentation website built with Next.js, React, and Fumadocs.

## Requirements

- Node.js 20.19 or later
- pnpm

## Getting Started

Install dependencies:

```bash
pnpm install
```

Start the development server:

```bash
pnpm dev
```

Open [http://localhost:3001/docs](http://localhost:3001/docs).

## Available Commands

| Command | Description |
| --- | --- |
| `pnpm dev` | Start the development server on port 3001 |
| `pnpm build` | Generate the last-modified manifest and build the production site |
| `pnpm start` | Start the production server on port 3001 |
| `pnpm test` | Run the test suite |
| `pnpm types:check` | Generate Fumadocs types and run TypeScript checks |
| `pnpm check` | Format, lint, and run tests |
| `pnpm postinstall` | Generate Fumadocs MDX artifacts |

## Content and Project Structure

```text
.
├── content/
│   └── docs/              # Documentation content
├── public/                # Static assets
├── scripts/               # Build and maintenance scripts
├── src/
│   ├── app/               # Next.js application routes
│   ├── components/        # Application components
│   └── lib/               # Shared utilities and integrations
├── cache/                 # Generated cache and metadata
├── next.config.mjs        # Next.js configuration
├── source.config.ts       # Fumadocs source configuration
├── package.json
└── pnpm-lock.yaml
```

Documentation navigation and page organization are managed through Fumadocs metadata files such as `meta.json`.

See the [Fumadocs documentation](https://fumadocs.dev/docs) for details about content collections and MDX.

## Content Validation

The repository includes scripts for checking documentation quality.

### Links

```bash
pnpm lint:links
pnpm lint:external-links
```

### Code blocks

```bash
pnpm lint:code
```

### Images

```bash
pnpm lint:images
```

### Agent readiness

```bash
pnpm lint:agent-ready
```

### Guides overview

```bash
pnpm lint:guides-overview
```

### Versions

```bash
pnpm lint:versions
```

### Spelling

```bash
pnpm lint:spellcheck
```

### Redirects

```bash
pnpm audit:redirects
pnpm audit:redirects:strict
```

Check Markdown redirect synchronization:

```bash
pnpm redirects:md:check
```

Update generated Markdown redirects:

```bash
pnpm redirects:md
```

## Generated Documentation Data

Some documentation data is generated from source files.

Generate the error reference:

```bash
pnpm generate:error-reference
```

Generate the extensions catalog:

```bash
pnpm generate:extensions-catalog
```

Check whether the extensions catalog is up to date:

```bash
pnpm check:extensions-catalog
```

## Shared Packages

The site consumes published packages rather than local monorepo workspaces.

- [`@kumo-group/docs-ui`](https://www.npmjs.com/package/@kumo-group/docs-ui) — shared documentation UI components and utilities.
- [`@kumo-group/eclipse`](https://www.npmjs.com/package/@kumo-group/eclipse) — shared design system and static assets.

Package versions are managed in the root `package.json` and `pnpm-lock.yaml`.

## Development Workflow

1. Install dependencies with `pnpm install`.
2. Start the local server with `pnpm dev`.
3. Edit documentation under `content/docs/`.
4. Update application code under `src/` when needed.
5. Run the relevant content checks and tests.
6. Run `pnpm build` before submitting changes.

## License

See [LICENSE](./LICENSE) for license information.
