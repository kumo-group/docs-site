# AGENTS.md — Kumo docs app

## Documentation taxonomy

Classify every documentation page as one of three kinds before writing or moving content:

1. **Reference**: Interface contracts. CLI commands, flags, REST API endpoints, parameters, configuration file fields, environment variables as interface contracts, API signatures, and error codes.
2. **Concepts**: Platform fundamentals. Projects, workspaces, branching, environment variables as a topic, and explanations of how things work.
3. **Guides**: Getting-started material and structured step-by-step instructions.

## Placement rules

1. Reference material belongs in the relevant reference area, such as `content/docs/cli/`, `content/docs/rest-api/`, or a section's `Reference` metadata group. Never document full flags, parameters, or endpoints inside a concept or guide page; link to the canonical reference instead.
2. A product section may keep a thin `cli-reference.mdx` pointer page linking into `cli/`. Keep it concise. Full command references belong in the CLI reference section.
3. The API section is named **REST API** (folder `rest-api`). Do not introduce "Management API" in titles, navigation, prose, or new URLs. Existing code identifiers and published package names retain their actual names.
4. Sidebar grouping is UI configuration in `src/lib/sidebar-sections.tsx`, not content structure. Do not add grouping separators to the root `content/docs/meta.json`.
5. Keep documentation pages under `content/docs/` and follow the existing Fumadocs MDX conventions. Do not create a parallel content source or bypass the configured documentation loader.

## Moving or renaming pages

1. Add redirects to the appropriate live redirect configuration in `next.config.mjs` or `vercel.json`, according to where the existing route is defined. Review nearby rules before adding one. Run the strict redirect audit after changing redirects.
2. Redirects must preserve the Markdown copy of documentation pages. The shared implementation in `markdown-redirects.mjs` handles Markdown redirect behaviour. Do not add separate `.md` redirect rules by hand when the existing transformation covers them. After editing `vercel.json`, run the repository's Markdown redirect synchronization and check commands.
3. Re-run the URL frontmatter generator after moving files:

   ```bash
   pnpm exec tsx scripts/add-url-frontmatter.ts
   ```

   Review the result. The required `url:` frontmatter can become stale after a move.
4. New top-level sections need an entry in `llmsSections` in `src/lib/llms.ts` when they should be included in the generated LLMS section index.
5. Do not rename versioned folders or change version metadata labels without checking `src/lib/version.ts` and `src/lib/versioned-sidebar-tree.ts`. These implementations depend on the existing paths and version labels. Preserve the current version-switching behaviour and existing public URLs.

## Product defects and documentation accuracy

Documentation must describe the intended and supported behaviour of the product being documented. Do not disguise a product defect as an intended workflow, and do not publish workarounds that teach readers to avoid a defect.

When a tool behaves incorrectly while writing or testing a page:

1. Do not put a workaround or a warning about the defect on the documentation page as a substitute for fixing it.
2. Reproduce the defect and identify the repository and team responsible for the tool.
3. Fix the defect in its owning repository when possible. Otherwise file an issue there with a clear reproduction.
4. Report the defect and what was done about it as a product issue, not as a documentation decision.
5. Write the page for the fixed behaviour. Hold the affected passage or pull request until a release contains the fix. If the documentation cannot wait, leave the affected instructions out and explain the omission in the pull request description.

This rule does not cover:

- Limitations of third-party software or services that the product does not own.
- Behaviour that is designed and intended.
- Features that do not exist yet. State clearly when a feature is not supported.

If it is unclear whether behaviour is defective or intentional, inspect the tool's source and design documentation, then ask the maintainers.

## Code blocks and command output

1. Put the command the reader runs in its own block before the output.
2. Use the language identifier that matches the actual command or output format. Use `bash` for shell commands and `text` for generic output.
3. Use a product-specific output language only when the current documentation UI explicitly supports it and its formatting rules are verified against the actual product output.
4. Do not assume that a code fence, renderer, syntax-highlighting rule, or output format inherited from an upstream project is a Kumo convention.
5. When copying a terminal session containing `$` prompts, split it into the command block and the output block. Remove echoed commands that are already shown in the preceding command block.
6. Preserve output exactly when formatting, symbols, or whitespace are significant. Do not invent or manually reconstruct terminal output.
7. Distinguish output produced by the documented product from output passed through by another tool or external service.

## Generated content

1. Generated content must not be hand-edited. Identify the canonical source and generator before changing generated files.
2. The ORM and CLI error-reference pages are generated by `scripts/generate-error-reference.mjs`. Use the repository's corresponding package script. Changes to generated wording or naming rules belong in the generator or canonical source, not in generated output.
3. The extensions catalog is generated by `scripts/generate-extensions-catalog.mjs` from the official and community extension registries. Use the repository's corresponding package script. Preserve generator markers and do not edit generated regions manually.
4. Review generated changes after every run. A generator must not silently overwrite unrelated documentation content.
5. Do not introduce remote repository fetching as a prerequisite for ordinary documentation builds. The current documentation source is maintained in this repository.

## Documentation structure and source configuration

1. `source.config.ts` defines the documentation collection rooted at `content/docs`. Do not create a second competing docs collection or bypass the configured Fumadocs source.
2. `src/lib/source.ts` owns the page loader and its page-tree plugins. Keep navigation transformations and custom icon handling consistent with that loader.
3. `content/docs/meta.json` describes the content tree. Sidebar presentation groups belong in `src/lib/sidebar-sections.tsx`; do not encode presentation-only groups into content metadata.
4. `src/lib/llms.ts` defines the LLMS section index and page coverage. When adding, moving, or removing a top-level section, check whether the LLMS index and its section files need corresponding changes.
5. Keep existing URL, canonical, metadata, and versioning conventions. Do not add a second URL scheme or duplicate page source to work around a routing issue.
6. Keep the docs application independently buildable. Do not assume a parent monorepo workspace or a former application's working directory.

## Validation

Run commands from the repository root.

1. Run the relevant link and content checks after changing documentation pages. Link checks do not replace redirect, version-routing, LLMS-prefix, or URL-frontmatter checks.
2. Run the strict redirect audit after adding or changing redirects.
3. Run the Markdown redirect synchronization and check commands after editing `vercel.json`.
4. Run the agent-readiness check after changing top-level sections, LLMS surfaces, or the OpenAPI explorer.
5. Run type checks and the production build after changing application code or build configuration.
6. Run version checks after pinning package versions. Every version pin presented as current must match the intended current release. Historical versions must be identified as historical, for example with a "since" note or an "Added in" column.
7. Run tests covering the affected implementation when changing renderers, routing, or other application behaviour.
8. Choose validation based on the files changed. Do not turn unrelated failures into blockers for independent documentation edits.
9. Use only commands declared in the root `package.json`. Do not assume commands or working directories from an upstream repository or another application.