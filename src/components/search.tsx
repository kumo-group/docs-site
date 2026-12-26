"use client";
import { UnifiedSearchDialog } from "@kumo-group/docs-ui/components/unified-search";
import type { SharedProps } from "fumadocs-ui/components/dialog/search";


// Search is only search. Ask AI has its own button beside the search field
// (ask-ai-button.tsx), and ⌘I / Ctrl+I (ai-chat-sidebar.tsx) opens it from any
// page.
export default function CustomSearchDialog(props: SharedProps) {
  return (
    <UnifiedSearchDialog
      {...props}
      api="/docs/api/search"
      placeholder="Search…"
    />
  );
}
