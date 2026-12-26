// Real-URL spec for the Markdown copy mechanism.
//
// Every docs page has a Markdown copy at `<url>.md`, served as text/plain by
// the /llms.mdx route (next.config.mjs rewrite). The redirect cases that used
// to live here pointed at Prisma-universe URLs whose destinations do not
// exist in this content tree; they were removed rather than re-invented.
// Redirect-chain cases are rebuilt once real redirects exist (batch 2 owns
// the next.config.mjs redirect table).
import { expect, test } from "@playwright/test";

test("a real page's Markdown copy serves 200 as text/plain", async ({ request }) => {
  const response = await request.get("/docs/turalyon/routing/parameters.md", {
    maxRedirects: 0,
  });
  expect(response.status()).toBe(200);
  expect(response.headers()["location"]).toBeUndefined();
  expect(response.headers()["content-type"]).toMatch(/^text\/plain/);
});

test("the docs index serves 200", async ({ request }) => {
  const response = await request.get("/docs", { maxRedirects: 0 });
  expect(response.status()).toBe(200);
});

test("a URL that is not a page returns the Markdown 404", async ({ request }) => {
  const response = await request.get("/docs/nope/not-a-page.md", {
    maxRedirects: 0,
  });
  expect(response.status()).toBe(404);
  expect(await response.text()).toMatch(/^# Not found/);
});
