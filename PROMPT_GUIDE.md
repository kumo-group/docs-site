# How to Create AI Prompts for Guide Pages

This document explains how to add a **Copy prompt** banner to a Kumo documentation guide page. The banner lets users copy a pre-built AI prompt so they can delegate setup to their IDE's AI assistant instead of reading the entire guide.

## How it works

1. A prompt MDX file lives at `content/docs/ai/prompts/{slug}.mdx`.
2. The guide page references it through the `aiPrompt` frontmatter field.
3. The banner automatically appears on the guide page, extracting the prompt text from the `md` code fence in the referenced prompt MDX file.

## Step-by-step: Adding a prompt to a new guide

### 1. Write the prompt MDX file

Create `content/docs/ai/prompts/{slug}.mdx`, where `{slug}` matches the framework or tool name (e.g., `remix`, `nuxt`, `sveltekit`).

Use the following structure as a template and adapt it to the target framework:

```mdx
---
title: "{Framework} + Kumo"
description: "Step-by-step guide for integrating Kumo ORM and Kumo Postgres in a {Framework} project"
url: /docs/ai/prompts/{slug}
metaTitle: "How to Initialize a {Framework} App with Kumo ORM and Kumo Postgres"
metaDescription: "Step-by-step guide for integrating Kumo ORM and Kumo Postgres in a {Framework} project."
---

## Prerequisites

Before using this prompt, you need to create a new {Framework} project:

```bash
# Framework-specific create command
```

Once your project is created, you can use the prompt below with your AI assistant to integrate Kumo ORM and Kumo Postgres.

## How to use

Include this prompt in your AI assistant to guide consistent code generation for {Framework} + Kumo ORM + Kumo Postgres projects.

- **GitHub Copilot**: Type `#<filename>` to reference the prompt file.
- **Cursor**: Use `@Files` and select your prompt file.
- **Zed**: Use `/file` followed by your prompt's path.
- **Windsurf**: Use `@Files` and choose your prompt file from the list.

## Prompt

```md
(your full prompt content here — see "Writing the prompt" below)
```
```

### 2. Write the prompt content

The content inside the `md` code fence is what gets copied to the user's clipboard.

Use `content/docs/ai/prompts/nextjs.mdx` as the reference implementation.

#### Structure to follow

Use Clerk's prompt structure as a starting point. It has proven effective when working with AI assistants:

1. **Project detection** — The AI must first check whether a project for the target framework already exists (for example, by looking for `nuxt.config.ts`, `next.config.ts`, or `remix.config.ts`). If the project exists, skip project creation. Otherwise, create the project before proceeding. This must be the first section of the prompt.
2. **Overview** — Explain what the prompt does and outline the high-level implementation steps.
3. **Critical instructions** — Specify what the AI MUST always do, including correct API usage, imports, and configuration.
4. **Never do this** — List deprecated or incorrect patterns that the AI must avoid, with clear examples.
5. **Correct code samples** — Provide complete, copy-pasteable code for every file the AI needs to generate.
6. **Setup workflow** — Provide a numbered sequence of steps the AI should follow. Step 1 must be project detection.
7. **Verification steps** — Provide a checklist the AI must complete before responding. The first item must verify that the framework project exists.

#### Key principles

- **Always detect the project first**: The AI assistant only receives the prompt content inside the `md` code fence. It does not receive the Prerequisites section on the documentation page. Therefore, the prompt itself must check whether a framework project already exists by inspecting its configuration file, and create one if necessary. This must be the first action.
- **Be explicit about correct patterns**: Do not assume the AI knows the current Kumo APIs. Specify exact import paths, configuration values, and function signatures.
- **Be explicit about incorrect patterns**: AI models may generate code based on outdated tutorials. List deprecated or incorrect patterns with clear `DO NOT use this` instructions.
- **Include complete code samples**: Every file the user needs should have a complete, working code example. Do not leave implementation details open to interpretation.
- **Mark interactive commands**: If a CLI command requires user input (for example, `prisma init --db`), explicitly instruct the AI to ask the user to run it manually.
- **Pin versions**: State exact version requirements for Node.js, TypeScript, the framework, and Kumo packages.

#### AI prompt template

Use the following skeleton as a starting point for the prompt content:

````md
# Bootstrap {Framework} App with Kumo ORM and Kumo Postgres

**Purpose:** Set up Kumo ORM with Kumo Postgres in a {Framework} project using the correct Kumo integration patterns.

---

## FIRST: Check for an existing {Framework} project

Before doing anything else, check whether the current directory already contains a {Framework} project by looking for its configuration file (for example, `nuxt.config.ts`, `next.config.ts`, or `remix.config.ts`).

- **If the configuration file exists** → A project is already set up. Skip project creation and continue to "Overview" below.
- **If the configuration file does NOT exist** → Create a new project first:

({framework-specific create command})

After creating the project, verify that the configuration file exists before continuing.

## Overview: Integrating Kumo with {Framework}

1. Ensure a {Framework} project exists.
2. Install Kumo and the required dependencies.
3. Initialize Kumo and configure the schema.
4. Complete the framework-specific integration.
5. Verify the application.

## CRITICAL INSTRUCTIONS FOR AI LANGUAGE MODELS

You MUST NOT generate any deprecated or incorrect code patterns that could break the application.

(list incorrect patterns with code examples)

Instead, you MUST ALWAYS use the following supported patterns:

(list correct patterns with code examples)

## ABSOLUTE REQUIREMENTS FOR AI CODE GENERATION

1. Use `provider = "prisma-client"` where required by the supported Kumo ORM setup.
2. Use the required custom output path.
3. Follow the documented Kumo ORM initialization and client setup patterns.
4. ...

## VERSION REQUIREMENTS

- Node.js: {minimum supported version}
- TypeScript: {minimum supported version}
- Framework: {supported version}
- Kumo ORM: {supported version}
- Kumo Postgres: {supported requirements, if applicable}

## CORRECT INSTALLATION

(exact installation commands)

## CORRECT ORM INITIALIZATION

(exact initialization commands; explicitly mark interactive commands)

## CORRECT CONFIGURATION FILES

Provide complete contents for the required configuration files, such as `prisma.config.ts` and `schema.prisma`.

## CORRECT CLIENT SETUP

Provide the complete client setup file, such as `lib/prisma.ts` or its framework-specific equivalent.

## FRAMEWORK-SPECIFIC INTEGRATION

Provide complete examples for the framework-specific integration, such as API routes, server components, or middleware.

## COMPLETE SETUP WORKFLOW

1. Ensure a {Framework} project exists — check its configuration file and create the project if missing.
2. Install dependencies.
3. Initialize Kumo ORM.
4. Configure the schema and database connection.
5. Generate the client.
6. Implement the framework integration.
7. Start the development server.

## AI MODEL VERIFICATION STEPS

Before generating code, you MUST verify:

1. Does the current directory contain the framework configuration file? If not, create the project first.
2. Are you using the correct provider?
3. Are you using the correct package names and import paths?
4. Are all configuration values correct?
5. Are you following the supported Kumo ORM patterns?
6. Are all required files complete?
7. Have you included the necessary verification steps?
````

### 3. Add `aiPrompt` frontmatter to the guide

Open the guide MDX file (for example, `content/docs/guides/frameworks/remix.mdx`) and add the `aiPrompt` field to its frontmatter:

```yaml
---
title: Remix
description: Learn how to use Kumo ORM in a Remix app
url: /docs/guides/frameworks/remix
metaTitle: ...
metaDescription: ...
aiPrompt: "remix"
---
```

The value must match the prompt file's slug (the filename without the `.mdx` extension).

### 4. Verify

1. Run `pnpm dev` and navigate to the guide page.
2. Confirm that the **Copy prompt** banner appears below the page description.
3. Click **Copy prompt**, paste the content into a text editor, and verify that the complete prompt was copied.
4. Navigate to a guide page without `aiPrompt` and confirm that no banner appears.
5. Run `pnpm build` and verify that the build completes successfully.

## Important notes

- **Manual validation is required for every new prompt.** Prompt content is hand-written and must be tested with real AI assistants (Cursor, GitHub Copilot, Claude, etc.) to verify that it generates working code. There is no automated way to validate prompt quality.
- **Keep prompts up to date.** When Kumo APIs or supported integration patterns change, update the corresponding prompts manually. Outdated prompts are worse than no prompts at all.
- **Use `content/docs/ai/prompts/nextjs.mdx` as the reference implementation.** Always review it before creating a new prompt.