import { source } from "@/lib/source";
import { getLLMText } from "@/lib/get-llm-text";
import { createLLMsFullResponse, getLLMsFullPages } from "@/lib/llms";
import { getBaseUrl, withDocsBasePath } from "@/lib/urls";

export const revalidate = false;

export async function GET() {
  const baseUrl = getBaseUrl();
  const llmsTxtUrl = `${baseUrl}${withDocsBasePath("/llms.txt")}`;

  const description = `# Kumo Documentation - Full Content Feed

This file contains the current Kumo documentation in machine-readable format.
For the documentation index, see ${llmsTxtUrl}.

---

`;

  const pages = getLLMsFullPages(source.getPages());

  return createLLMsFullResponse(description, pages, getLLMText);
}
