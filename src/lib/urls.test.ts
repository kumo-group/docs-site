import assert from "node:assert/strict";
import test from "node:test";
import { withMarkdownPath } from "./urls";

test("nested pages get the docs base path and an .mdx extension", () => {
  assert.equal(
    withMarkdownPath("/turalyon/routing/parameters"),
    "/docs/turalyon/routing/parameters.mdx",
  );
  assert.equal(
    withMarkdownPath("/docs/turalyon/routing/parameters"),
    "/docs/turalyon/routing/parameters.mdx",
  );
});

test("the root page is /docs/index.mdx, because /docs.mdx is outside the app's basePath", () => {
  assert.equal(withMarkdownPath("/"), "/docs/index.mdx");
  assert.equal(withMarkdownPath("/docs"), "/docs/index.mdx");
  assert.equal(withMarkdownPath("/", "md"), "/docs/index.md");
});
