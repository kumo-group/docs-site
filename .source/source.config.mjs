// source.config.ts
import remarkDirective from "remark-directive";
import { remarkDirectiveAdmonition, remarkMdxFiles } from "fumadocs-core/mdx-plugins";
import { remarkImage } from "fumadocs-core/mdx-plugins";
import { defineConfig, defineDocs, frontmatterSchema, metaSchema } from "fumadocs-mdx/config";
import lastModified from "fumadocs-mdx/plugins/last-modified";
import { z } from "zod";
import convert from "npm-to-yarn";

// src/lib/remark-console-utm.ts
import { visit } from "unist-util-visit";
var CONSOLE_HOST = "console.prisma.io";
var remarkConsoleUtm = () => (tree, vfile) => {
  const filePath = vfile.path ?? "";
  const isV6 = filePath.includes("content/docs.v6/") || filePath.includes("content/docs/orm/v6/");
  const utmSource = isV6 ? "docs-v6" : "docs";
  const sectionMatch = filePath.match(/content\/docs(?:\.v6)?\/([^/]+)/);
  const section = sectionMatch?.[1] ?? "unknown";
  visit(tree, "link", (node) => {
    let url;
    try {
      url = new URL(node.url);
    } catch {
      return;
    }
    if (url.hostname !== CONSOLE_HOST) return;
    if (url.searchParams.has("utm_source")) return;
    url.searchParams.set("utm_source", utmSource);
    url.searchParams.set("utm_medium", "content");
    url.searchParams.set("utm_content", section);
    node.url = url.toString();
  });
};
var remark_console_utm_default = remarkConsoleUtm;

// src/lib/remark-dark-image.ts
import { existsSync } from "node:fs";
import { extname, join } from "node:path";
import { visit as visit2 } from "unist-util-visit";
function remarkDarkImage({
  publicDir = join(process.cwd(), "public")
} = {}) {
  return (tree) => {
    visit2(tree, "image", (node) => {
      if (!node.url.startsWith("/")) return;
      const ext = extname(node.url);
      if (!ext) return;
      const darkUrl = `${node.url.slice(0, -ext.length)}-dark${ext}`;
      let darkPath;
      try {
        darkPath = decodeURI(darkUrl);
      } catch {
        return;
      }
      if (!existsSync(join(publicDir, darkPath))) return;
      node.data ??= {};
      node.data.hProperties ??= {};
      node.data.hProperties.dataDarkSrc = darkUrl;
    });
  };
}

// src/lib/last-modified.ts
import { execFileSync } from "node:child_process";
import { existsSync as existsSync2, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
var MANIFEST_FILE = path.join("cache", "last-modified.json");
var CONTENT_DIR = "content/docs";
var ISOLATED_GIT_ENV = {
  GIT_DIR: void 0,
  GIT_WORK_TREE: void 0,
  GIT_INDEX_FILE: void 0,
  GIT_COMMON_DIR: void 0,
  GIT_OBJECT_DIRECTORY: void 0,
  GIT_ALTERNATE_OBJECT_DIRECTORIES: void 0
};
function describeGitError(error) {
  const { stderr, message } = error;
  const line = String(stderr ?? "").split("\n").map((text) => text.trim()).find(Boolean);
  return (line ?? String(message ?? error)).replace(/(\w+:\/\/)[^/@\s]+@/g, "$1***@");
}
var runGit = (cwd, args, options = {}) => {
  try {
    return execFileSync("git", args, {
      cwd,
      encoding: "utf8",
      maxBuffer: 256 * 1024 * 1024,
      stdio: ["ignore", "pipe", options.onError ? "pipe" : "ignore"],
      timeout: options.timeout ?? 6e4,
      env: { ...process.env, GIT_TERMINAL_PROMPT: "0", ...options.env }
    });
  } catch (error) {
    options.onError?.(describeGitError(error));
    return void 0;
  }
};
var COMMIT_PREFIX = "commit:";
var SHA = /^[0-9a-f]{40}$/;
function gitLogArgs(revision, pathspec) {
  return [
    "log",
    revision,
    // Follow the branch itself; with -m a merge lists what it brought in,
    // dated when it landed rather than when the merged commits were made.
    "--first-parent",
    "-m",
    // A move dates the new path; rename detection would also need file
    // contents, which a history fetched with --filter=blob:none does not have.
    "--no-renames",
    "-z",
    "--format=commit:%H %cI",
    "--name-only",
    "--",
    pathspec
  ];
}
function parseGitLog(stdout, boundaryCommits = /* @__PURE__ */ new Set()) {
  const dates = /* @__PURE__ */ new Map();
  const seen = /* @__PURE__ */ new Set();
  let date;
  for (const record of stdout.split("\0")) {
    const entry = record.startsWith("\n") ? record.slice(1) : record;
    if (entry.startsWith(COMMIT_PREFIX)) {
      const [sha = "", committedAt = ""] = entry.slice(COMMIT_PREFIX.length).trim().split(" ");
      const instant = new Date(committedAt);
      date = boundaryCommits.has(sha) || Number.isNaN(instant.getTime()) ? void 0 : instant.toISOString();
      continue;
    }
    if (!entry || seen.has(entry)) continue;
    seen.add(entry);
    if (date) dates.set(entry, date);
  }
  return dates;
}
function resolveRemote(env, originUrl) {
  const name = /^[A-Za-z0-9_.-]+$/;
  const { VERCEL_GIT_PROVIDER, VERCEL_GIT_REPO_OWNER, VERCEL_GIT_REPO_SLUG } = env;
  if (VERCEL_GIT_PROVIDER === "github" && VERCEL_GIT_REPO_OWNER && VERCEL_GIT_REPO_SLUG && name.test(VERCEL_GIT_REPO_OWNER) && name.test(VERCEL_GIT_REPO_SLUG)) {
    return `https://github.com/${VERCEL_GIT_REPO_OWNER}/${VERCEL_GIT_REPO_SLUG}.git`;
  }
  const { GITHUB_SERVER_URL, GITHUB_REPOSITORY } = env;
  if (GITHUB_SERVER_URL?.startsWith("https://") && GITHUB_REPOSITORY && /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(GITHUB_REPOSITORY)) {
    return `${GITHUB_SERVER_URL.replace(/\/+$/, "")}/${GITHUB_REPOSITORY}.git`;
  }
  const origin = originUrl?.trim();
  return origin?.startsWith("https://") ? origin : void 0;
}
function resolveCommit(env, localHead) {
  for (const candidate of [localHead?.trim(), env.VERCEL_GIT_COMMIT_SHA, env.GITHUB_SHA]) {
    if (candidate && SHA.test(candidate)) return candidate;
  }
  return void 0;
}
function findAppPrefix(appDir, git) {
  const prefix = git(appDir, ["rev-parse", "--show-prefix"]);
  if (prefix !== void 0) return prefix.trim();
  for (let dir = appDir; ; dir = path.dirname(dir)) {
    if (existsSync2(path.join(dir, "pnpm-workspace.yaml"))) {
      const relative = path.relative(dir, appDir).split(path.sep).join("/");
      return relative ? `${relative}/` : "";
    }
    if (path.dirname(dir) === dir) return void 0;
  }
}
function getShallowBoundary(cwd, git) {
  if (git(cwd, ["rev-parse", "--is-shallow-repository"])?.trim() !== "true") return void 0;
  const shallowFile = git(cwd, ["rev-parse", "--path-format=absolute", "--git-path", "shallow"]);
  try {
    return new Set(
      readFileSync(shallowFile?.trim() ?? "", "utf8").split("\n").filter(Boolean)
    );
  } catch {
    return null;
  }
}
function readFetchedHistory(remote, commit, pathspec, git) {
  const dir = mkdtempSync(path.join(tmpdir(), "docs-last-modified-"));
  let reason = "unknown error";
  const onError = (message) => {
    reason = message;
  };
  try {
    if (git(dir, ["init", "--quiet", "--bare"], { env: ISOLATED_GIT_ENV, onError }) === void 0) {
      return { error: `git init: ${reason}` };
    }
    const fetched = git(
      dir,
      ["fetch", "--quiet", "--no-tags", "--filter=blob:none", remote, commit],
      { timeout: 18e4, env: ISOLATED_GIT_ENV, onError }
    );
    if (fetched === void 0) return { error: `git fetch: ${reason}` };
    const log = git(dir, gitLogArgs(commit, pathspec), {
      env: { ...ISOLATED_GIT_ENV, GIT_NO_LAZY_FETCH: "1" },
      onError
    });
    return log === void 0 ? { error: `git log: ${reason}` } : { dates: parseGitLog(log) };
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}
function collectLastModified({
  appDir,
  env = process.env,
  fetchHistory = false,
  remote,
  git = runGit
}) {
  const prefix = findAppPrefix(appDir, git);
  if (prefix === void 0) return { history: "none", files: {} };
  const pathspec = `${prefix}${CONTENT_DIR}`;
  const toManifest = (history, commit2, dates) => {
    const files = {};
    for (const [file, date] of [...dates].sort(([a], [b]) => a.localeCompare(b))) {
      if (!file.startsWith(`${pathspec}/`) || !/\.mdx?$/.test(file)) continue;
      const relative = file.slice(prefix.length);
      if (existsSync2(path.join(appDir, relative))) files[relative] = date;
    }
    return { ...commit2 ? { commit: commit2 } : {}, history, files };
  };
  const topLevel = git(appDir, ["rev-parse", "--show-toplevel"])?.trim();
  const commit = resolveCommit(env, topLevel ? git(appDir, ["rev-parse", "HEAD"]) : void 0);
  const boundary = topLevel ? getShallowBoundary(topLevel, git) : void 0;
  if (topLevel && boundary === void 0) {
    const log = git(topLevel, gitLogArgs("HEAD", pathspec));
    if (log !== void 0) return toManifest("local", commit, parseGitLog(log));
  }
  let fetchError;
  if (fetchHistory && !commit) {
    fetchError = "no commit to fetch (no local HEAD, VERCEL_GIT_COMMIT_SHA or GITHUB_SHA)";
  } else if (fetchHistory && commit) {
    const origin = topLevel ? git(topLevel, ["remote", "get-url", "origin"]) : void 0;
    const url = remote ?? resolveRemote(env, origin);
    const fetched = url ? readFetchedHistory(url, commit, pathspec, git) : {
      error: "no repository to fetch from (no VERCEL_GIT_* or GITHUB_* variables, no https origin)"
    };
    if ("dates" in fetched) return toManifest("fetched", commit, fetched.dates);
    fetchError = fetched.error;
  }
  const fallback = (manifest) => fetchError ? { ...manifest, fetchError } : manifest;
  if (topLevel && boundary) {
    const log = git(topLevel, gitLogArgs("HEAD", pathspec));
    if (log !== void 0) {
      return fallback(toManifest("shallow", commit, parseGitLog(log, boundary)));
    }
  }
  return fallback(toManifest("none", commit, /* @__PURE__ */ new Map()));
}
function readManifest(file) {
  try {
    const parsed = JSON.parse(readFileSync(file, "utf8"));
    if (!parsed || typeof parsed.files !== "object" || parsed.files === null) return void 0;
    return { history: parsed.history ?? "none", commit: parsed.commit, files: parsed.files };
  } catch {
    return void 0;
  }
}
function lookupLastModified(manifest, appDir, filePath) {
  const relative = path.relative(appDir, path.resolve(appDir, filePath)).split(path.sep).join("/");
  const value = manifest.files[relative];
  if (!value) return void 0;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? void 0 : date;
}
function loadManifest(appDir, git = runGit) {
  const manifest = readManifest(path.join(appDir, MANIFEST_FILE));
  const head = git(appDir, ["rev-parse", "HEAD"])?.trim();
  if (manifest && (!head || !manifest.commit || manifest.commit === head)) return manifest;
  return collectLastModified({ appDir, fetchHistory: false, git });
}
var manifestPromise;
async function docsLastModified(filePath) {
  const appDir = process.cwd();
  manifestPromise ??= Promise.resolve().then(() => loadManifest(appDir));
  return lookupLastModified(await manifestPromise, appDir, filePath);
}

// src/lib/badge-types.ts
var BADGE_TYPES = [
  "early-access",
  "release-candidate",
  "beta",
  "deprecated",
  "preview"
];

// src/lib/npm-to-vlt.ts
var SCRIPT_SHORTHANDS = /^npm (start|test|stop|restart)(?=\s|$)/;
function convertSegment(segment) {
  return segment.replace(/^npx((?: -\S*(?: (?<=(?:-p|--package) )\S+)?)*) /, (_, options) => {
    const yes = / (?:-y|--yes)(?=\s|$)/.test(options) ? " --yes" : "";
    const pkg = options.match(/ (?:-p|--package)[ =](\S+)/)?.[1];
    return `vlx${yes}${pkg ? ` --package=${pkg}` : ""} `;
  }).replace(/^npm (?:install|i|add)(?=\s|$)/, "vlt install").replace(/^npm (?:uninstall|remove|rm|un)(?=\s|$)/, "vlt uninstall").replace(/^npm init(?: -y| --yes)?$/, "vlt init").replace(/^npm (?:init|create) (.+)$/s, (_, args) => {
    const [own, ...rest] = args.split(/ (?=--(?:\s|$))/);
    const withoutYes = own.replace(/(^| )(?:-y|--yes)(?= |$)/g, "").trim();
    const yes = withoutYes === own ? "" : "--yes ";
    return ["vlt create " + yes + withoutYes, ...rest].join(" ");
  }).replace(SCRIPT_SHORTHANDS, "vlt run $1").replace(/^npm (run|pkg|ls)(?=\s|$)/, "vlt $1");
}
function separateFlags(command) {
  const head = command.match(/^(?:vlx(?: --yes)?(?: --package=\S+)?|vlt create(?: --yes)?) /)?.[0];
  if (!head || head.startsWith("vlt") && /\s--(?=\s|$)/.test(command)) return command;
  const flag = command.slice(head.length).split(/\s[|;>&]/)[0].search(/(?:^|\s)(?:-|\u0001)/);
  if (flag === -1) return command;
  const at = head.length + flag + (/\s/.test(command[head.length + flag]) ? 1 : 0);
  const before = command.slice(0, at).match(/\\\n\s*$/);
  const insertAt = before ? at - before[0].length : at;
  return `${command.slice(0, insertAt)}-- ${command.slice(insertAt)}`;
}
function hasUnsupportedOptions(segment) {
  if (!segment.startsWith("npx ")) return false;
  const rest = segment.slice("npx".length).replace(/^((?: (?:-y|--yes))*) (?:-p|--package)[ =]\S+/, "$1").replace(/^(?: (?:-y|--yes))+(?=\s)/, "").replace(/^ --(?=\s)/, "");
  return /^\s+(?:-|\u0001)/.test(rest);
}
function npmToVlt(code) {
  const quoted = [];
  const unquoted = code.replace(
    /(?<=^|\s)#[^\n]*|"(?:\\.|[^"\\])*"|'[^']*'/g,
    // A quoted flag keeps a marker of its own, because it still needs a `--`.
    (text) => `${/^["']-/.test(text) ? "" : "\0"}${quoted.push(text) - 1}\0`
  );
  const commands = unquoted.split(/(?<!\\)\n/).map((command) => command.split(" && "));
  if (commands.flat().some(hasUnsupportedOptions)) return void 0;
  return commands.map(
    (segments) => segments.map((segment) => separateFlags(convertSegment(segment))).join(" && ")
  ).join("\n").replace(/[\u0000\u0001](\d+)\u0000/g, (_, index) => quoted[Number(index)]);
}

// source.config.ts
import { rehypeCodeOptions } from "@kumo-group/docs-ui/mdx/rehype-code-options";
function convertLine(cmd, pm) {
  return cmd.split("\n").map((line) => {
    if ((pm === "pnpm" || pm === "yarn") && /^npx (tsc|prisma)(?=\s|$)/.test(line)) {
      return line.replace(/^npx/, pm);
    }
    const m = line.match(/^npm create ([^\s]+@latest)((?:\s+--\s*.*)?)$/);
    if (m) {
      const pkg = m[1];
      const flags = m[2].replace(/^\s+--\s*/, " ").trim();
      const f = flags ? ` ${flags}` : "";
      switch (pm) {
        case "npm":
          return line;
        case "pnpm":
          return `pnpm create ${pkg}${f}`;
        case "yarn":
          return `yarn create ${pkg}${f}`;
        case "bun":
          return `bun create ${pkg}${f}`;
      }
    }
    return convert(line.replace(/^npm init -y$/, "npm init"), pm);
  }).join("\n");
}
var docs = defineDocs({
  dir: "content/docs",
  docs: {
    // Keep hundreds of compiled MDX modules out of Compute's startup heap.
    async: process.env.COMPOSER_BUILD === "1",
    schema: frontmatterSchema.extend({
      image: z.string().optional(),
      badge: z.enum(BADGE_TYPES).optional(),
      url: z.string(),
      metaTitle: z.string(),
      metaDescription: z.string(),
      // Docs-relative URL of the page this one consolidates into, e.g.
      // `/orm/v7/more/troubleshooting/nuxt`. Set only where two docs URLs are
      // materially the same document; pages are self-canonical otherwise.
      canonical: z.string().optional(),
      // When the page was first published, for its TechArticle structured data
      // (structured-data.tsx), e.g. `datePublished: 2024-03-01`. Quoted or not,
      // the value parses as a string and becomes a Date here. An empty, numeric
      // or unparseable value fails the build (without `z.string()` first, an
      // empty or numeric one would become a 1970 date); a page that sets none
      // gets no `datePublished`.
      datePublished: z.string().pipe(z.coerce.date()).optional(),
      aiPrompt: z.string().optional(),
      noindex: z.boolean().optional(),
      // Visually hides the docs sidebar on landing pages; the pages stay in
      // navigation, search, sitemap, and llms.txt.
      hideSidebar: z.boolean().optional(),
      // A short name for the sidebar (and the page path and previous / next
      // links) when the title is too long to fit there on one line. The
      // page's own title, search entry and metadata keep the full title.
      sidebarTitle: z.string().optional()
    }),
    postprocess: {
      includeProcessedMarkdown: true
    }
  },
  meta: {
    schema: metaSchema.extend({
      hiddenPages: z.array(z.string()).optional()
    })
  }
});
var prismaOutputLanguage = {
  name: "prisma-output",
  scopeName: "source.prisma-output",
  patterns: [],
  repository: {}
};
var source_config_default = defineConfig({
  // Dates come from cache/last-modified.json, written before the build from
  // full git history (fetched when the build host has none); see
  // src/lib/last-modified.ts.
  plugins: [lastModified({ versionControl: docsLastModified })],
  mdxOptions: {
    // Class-based Shiki token colours instead of a style attribute per token.
    rehypeCodeOptions: {
      ...rehypeCodeOptions,
      langs: [...rehypeCodeOptions.langs ?? [], prismaOutputLanguage]
    },
    remarkPlugins: [
      remarkDirective,
      [
        remarkDirectiveAdmonition,
        {
          types: {
            note: "info",
            tip: "info",
            info: "info",
            warn: "warning",
            warning: "warning",
            danger: "error",
            success: "success",
            ppg: "ppg",
            error: "error"
          }
        }
      ],
      [remarkImage, { useImport: false }],
      remarkDarkImage,
      remarkMdxFiles,
      remark_console_utm_default
    ],
    remarkCodeTabOptions: {
      parseMdx: true
    },
    remarkNpmOptions: {
      persist: {
        id: "package-manager"
      },
      // npm first, so it is the default tab: the docs recommend Node.js and
      // the npm that ships with it, and the .md output uses npm commands.
      packageManagers: [
        { command: (cmd) => convertLine(cmd, "npm"), name: "npm" },
        { command: (cmd) => convertLine(cmd, "pnpm"), name: "pnpm" },
        { command: (cmd) => convertLine(cmd, "yarn"), name: "yarn" },
        {
          command: (cmd) => {
            const converted = convertLine(cmd, "bun");
            if (!converted) return void 0;
            return converted.replace(/^bun x (prisma(?:@\S+)? init\b)/gm, "bunx --bun $1").replace(/^bun x /gm, "bunx ");
          },
          name: "bun"
        },
        { command: npmToVlt, name: "vlt" }
      ]
    }
  }
});
export {
  source_config_default as default,
  docs
};
