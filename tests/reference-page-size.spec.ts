import { expect, test } from "@playwright/test";

// The longest reference pages. Markup repeated for every code token, table cell
// or heading once took them past 2 MB; see src/lib/packed-markup.ts and the
// "elements a long page repeats" rules in src/app/global.css.
const MAX_BYTES = 2_000_000;

for (const path of [
  "/docs/turalyon/api",
  "/docs/melon/api",
]) {
  test(`${path} stays under ${MAX_BYTES} bytes of HTML`, async ({ request }) => {
    const response = await request.get(path);
    expect(response.ok()).toBe(true);
    expect((await response.body()).byteLength).toBeLessThan(MAX_BYTES);
  });
}
