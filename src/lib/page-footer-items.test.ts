// Test scaffold for getPageFooterItems.
//
// The original suite validated getPageFooterItems against a fictional page
// tree (a status.kumose.cc external link) that does not exist in
// the real content tree (shark/turalyon/melon, plain children). The fake
// tree data was removed and must not be re-invented: rebuild these cases
// from the actual source.pageTree after batch 2 reworks the
// versioned-sidebar-tree dependency that getPageFooterItems relies on.
import assert from "node:assert/strict";
import test from "node:test";
import type * as PageTree from "fumadocs-core/page-tree";
// @ts-expect-error Node's TypeScript test runner requires the explicit extension.
import { getPageFooterItems } from "./page-footer-items.ts";

export type _PageTree = PageTree.Root;
export type _Assert = typeof assert;
export const _test = test;
export const _getPageFooterItems = getPageFooterItems;
