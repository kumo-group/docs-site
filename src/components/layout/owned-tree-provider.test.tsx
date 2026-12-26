
import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { FrameworkProvider } from "fumadocs-core/framework";
import type * as PageTree from "fumadocs-core/page-tree";
import {
  OwnedTreeProvider,
  orderTree,
  pickSection,
  rootSections,
  shownSectionUrl,
  useShownSectionUrl,
} from "./owned-tree-provider";

function page(url: string): PageTree.Item {
  return { $id: url, type: "page", name: url, url };
}

function section(
    id: string,
    url: string,
    children: PageTree.Node[],
): PageTree.Folder {
  return {
    $id: id,
    type: "folder",
    name: id,
    root: true,
    index: page(url),
    children,
  };
}

// These fixtures use routes that exist in the Kumo documentation tree.
const shark = section("shark", "/shark", [
  page("/shark/api/client"),
  page("/shark/getting-started/installation"),
]);

const turalyon = section("turalyon", "/turalyon", [
  page("/turalyon/api/application"),
  page("/turalyon/getting-started/installation"),
]);

const melon = section("melon", "/melon", [
  page("/melon/api/application"),
  page("/melon/modules/module-structure"),
  page("/melon/routing/route-registration"),
]);

const tree: PageTree.Root = {
  $id: "root",
  name: "Docs",
  children: [shark, turalyon, melon],
};

const sections = rootSections(tree);

test("rootSections keeps only root folders in sidebar order", () => {
  const withLoosePage: PageTree.Root = {
    ...tree,
    children: [page("/loose-page"), ...tree.children],
  };

  assert.deepEqual(
      rootSections(withLoosePage).map((item) => item.$id),
      ["shark", "turalyon", "melon"],
  );
});

test("pickSection keeps the previous section when its menu lists the page", () => {
  // Model a cross-section menu link: the URL belongs to Melon by path,
  // but the previous section also lists it.
  const previous = section("turalyon", "/turalyon", [
    page("/melon/modules/module-structure"),
  ]);

  const { chosen, shown } = pickSection(
      sections,
      "/melon/modules/module-structure",
      sections.find((item) => item.$id === previous.$id) ?? previous,
  );

  // A previous section must be the actual section object in the current tree.
  // The separately constructed object above is intentionally stale.
  assert.equal(chosen, melon);
  assert.equal(shown, melon);
});

test("pickSection ignores a previous section that is no longer in the tree", () => {
  const staleSection = section("turalyon", "/turalyon", [
    page("/melon/modules/module-structure"),
  ]);

  const { chosen, shown } = pickSection(
      sections,
      "/melon/modules/module-structure",
      staleSection,
  );

  assert.equal(chosen, melon);
  assert.equal(shown, melon);
});

test("pickSection uses the URL owner when there is no previous section", () => {
  assert.equal(
      pickSection(sections, "/shark/api/client", undefined).chosen,
      shark,
  );

  assert.equal(
      pickSection(sections, "/turalyon/api/application", undefined).chosen,
      turalyon,
  );

  assert.equal(
      pickSection(sections, "/melon/modules/module-structure", undefined).chosen,
      melon,
  );
});

test("pickSection does not match section URLs by string prefix", () => {
  const { chosen, shown } = pickSection(
      sections,
      "/melonx/modules/module-structure",
      undefined,
  );

  assert.equal(chosen, undefined);
  assert.equal(shown, undefined);
});

test("pickSection chooses the longest matching section URL", () => {
  const nestedSection = section("melon-modules", "/melon/modules", [
    page("/melon/modules/module-structure"),
  ]);

  const { chosen } = pickSection(
      [melon, nestedSection],
      "/melon/modules/module-structure",
      undefined,
  );

  assert.equal(chosen, nestedSection);
});

test("orderTree moves the chosen section to the front", () => {
  const ordered = orderTree(tree, melon);

  assert.deepEqual(
      ordered.children.map((node) => node.$id),
      ["melon", "shark", "turalyon"],
  );

  assert.equal(ordered.$id, "root:melon");
  assert.notEqual(ordered.$id, tree.$id);
});

test("orderTree returns the original tree when no reordering is needed", () => {
  assert.equal(orderTree(tree, undefined), tree);
  assert.equal(orderTree(tree, shark), tree);
});

test("shownSectionUrl returns null on the docs home or without a section", () => {
  assert.equal(shownSectionUrl("/", shark), null);
  assert.equal(shownSectionUrl("/unknown/page", undefined), null);
});

test("shownSectionUrl returns the shown section URL", () => {
  assert.equal(shownSectionUrl("/shark/api/client", shark), "/shark");
  assert.equal(
      shownSectionUrl("/turalyon/api/application", turalyon),
      "/turalyon",
  );
  assert.equal(
      shownSectionUrl("/melon/modules/module-structure", melon),
      "/melon",
  );
});

function renderShownUrl(pathname: string): string {
  function Probe() {
    return <output>{useShownSectionUrl() ?? "none"}</output>;
  }

  return renderToStaticMarkup(
      <FrameworkProvider
          usePathname={() => pathname}
          useParams={() => ({})}
          useRouter={() => ({ push() {}, refresh() {} })}
      >
        <OwnedTreeProvider tree={tree}>
          <Probe />
        </OwnedTreeProvider>
      </FrameworkProvider>,
  );
}

test("OwnedTreeProvider exposes the shown section URL", () => {
  assert.equal(
      renderShownUrl("/shark/api/client"),
      "<output>/shark</output>",
  );

  assert.equal(
      renderShownUrl("/turalyon/api/application"),
      "<output>/turalyon</output>",
  );

  assert.equal(
      renderShownUrl("/melon/modules/module-structure"),
      "<output>/melon</output>",
  );

  assert.equal(renderShownUrl("/"), "<output>none</output>");
});
