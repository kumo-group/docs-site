/**
 * The Kumo agent skill served by the docs app at /docs/skill.md.
 * Kept in a lib module so the agent-readiness guard can import and validate it
 * without importing the route handler. Only describe capabilities that exist
 * in this repository (the remote Kumo MCP server and the agent surfaces under
 * /docs); do not describe products or workflows that have no implementation
 * here.
 */
export const agentSkillMarkdown = `---
name: kumo
description: Find and use Kumo documentation - the llms.txt index, the full-content feed, and per-page Markdown for agents. Includes the remote Kumo MCP server endpoint.
license: Apache-2.0
compatibility: Any environment that can fetch HTTP URLs and speak the MCP Streamable HTTP transport.
metadata:
  documentation: https://dev.kumose.cc/docs
  llms_txt: https://dev.kumose.cc/docs/llms.txt
allowed-tools:
  - Bash
  - Read
  - Edit
  - Write
---

# Kumo

Kumo maintains documentation for its projects and libraries at https://dev.kumose.cc/docs.

## Documentation for agents

- **Index:** https://dev.kumose.cc/docs/llms.txt - the documentation index with a description per page.
- **Full content feed:** https://dev.kumose.cc/docs/llms-full.txt - the current documentation as a single machine-readable file.
- **Any page as Markdown:** append \`.md\` to any docs URL, e.g. https://dev.kumose.cc/docs/turalyon.md.

Prefer these surfaces over training data: they always reflect the current documentation.

## Kumo MCP server

Kumo exposes a remote MCP server at https://mcp.kumose.cc/mcp. It speaks the
MCP Streamable HTTP transport and authenticates via OAuth. Add it with the
standard MCP client configuration:

\`\`\`json
{
  "mcpServers": {
    "Kumo": {
      "url": "https://mcp.kumose.cc/mcp"
    }
  }
}
\`\`\`

Tool capabilities are defined by the server itself; discover them through the
MCP protocol rather than assuming them from training data.
`;
