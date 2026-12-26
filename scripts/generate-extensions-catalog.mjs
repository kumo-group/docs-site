
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import officialRegistry from "@kumo-group/docs-ui/data/extensions/official" with {
      type: "json",
      };
import communityRegistry from "@kumo-group/docs-ui/data/extensions/community" with {
      type: "json",
      };

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = join(HERE, "..");
const CONTENT_DIR = join(REPO_ROOT, "content/docs");

const MARKER =
    /(\{\/\* extensions-catalog:start([^*]*)\*\/\}\n)([\s\S]*?)(\{\/\* extensions-catalog:end \*\/\})/g;

const DATABASE_LABELS = {
  postgresql: "PostgreSQL",
  mongodb: "MongoDB",
  sqlite: "SQLite",
  mysql: "MySQL",
  mariadb: "MariaDB",
  cockroachdb: "CockroachDB",
  mssql: "SQL Server",
  indexeddb: "IndexedDB",
};

const LEVEL_LABELS = {
  "release-candidate": "Release Candidate",
  preview: "Preview",
  "early-access": "Early Access",
};

function collectMdxFiles(directory) {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const path = join(directory, entry.name);

    if (entry.isDirectory()) {
      return collectMdxFiles(path);
    }

    return entry.isFile() && /\.mdx?$/.test(entry.name) ? [path] : [];
  });
}

function maturityNote(entry) {
  if (entry.level === "ga") return "";

  if (entry.level === null) {
    return entry.source === "community" ? " (maturity level not given)" : "";
  }

  const label = LEVEL_LABELS[entry.level];

  if (label === undefined) {
    throw new Error(
        `No label for maturity level "${entry.level}" of ${entry.slug}`,
    );
  }

  return ` ([${label}](/versioning-and-support#maturity-levels))`;
}

function escapeCell(value) {
  return value.replace(/\\/g, "\\\\").replace(/\|/g, "\\|");
}

function renderTable(entries, options) {
  const rows = entries.filter((entry) => {
    if (options.tag && !entry.tags.includes(options.tag)) return false;
    if (options["not-tag"] && entry.tags.includes(options["not-tag"])) {
      return false;
    }
    if (options.source && entry.source !== options.source) return false;
    return true;
  });

  const header = [
    "| Name | What it adds | Package | Databases | By |",
    "| --- | --- | --- | --- | --- |",
  ];

  const body = rows.map((entry) => {
    const name = `[${escapeCell(entry.name)}](https://www.prisma.io/extensions/${entry.slug})`;
    const pkg = `\`${entry.package}\``;
    const databases = entry.databases
        .map((slug) => DATABASE_LABELS[slug] ?? slug.charAt(0).toUpperCase() + slug.slice(1))
        .join(", ");

    const by =
        entry.source === "official"
            ? "Kumo"
            : `[${escapeCell(entry.author.name)}](${entry.author.url})`;

    return `| ${name}${maturityNote(entry)} | ${escapeCell(entry.tldr)} | ${pkg} | ${databases} | ${by} |`;
  });

  return [...header, ...body].join("\n");
}

function parseOptions(raw) {
  const options = {};

  for (const pair of raw.trim().split(/\s+/).filter(Boolean)) {
    const [key, value] = pair.split("=");

    if (key && value) options[key] = value;
  }

  return options;
}

const official = officialRegistry.filter((entry) => entry.hidden !== true);
const community = communityRegistry.filter((entry) => entry.hidden !== true);
const byName = (a, b) => a.name.localeCompare(b.name);
const entries = [...official.sort(byName), ...community.sort(byName)];

const check = process.argv.includes("--check");
const files = collectMdxFiles(CONTENT_DIR);

let matchedFiles = 0;
let staleFiles = 0;

for (const file of files) {
  const current = readFileSync(file, "utf8");
  let matched = false;

  const next = current.replace(
      MARKER,
      (_match, start, rawOptions, _body, end) => {
        matched = true;
        return `${start}${renderTable(entries, parseOptions(rawOptions))}\n${end}`;
      },
  );

  if (!matched) continue;

  matchedFiles += 1;
  const label = relative(REPO_ROOT, file);

  if (next === current) {
    console.log(`Up to date: ${label}`);
    continue;
  }

  if (check) {
    staleFiles += 1;
    console.error(`Stale catalog table: ${label}`);
    continue;
  }

  writeFileSync(file, next);
  console.log(`Regenerated: ${label}`);
}

if (matchedFiles === 0) {
  console.log("No extensions-catalog markers found; nothing to regenerate.");
}

if (check && staleFiles > 0) {
  console.error(
      `\n${staleFiles} file(s) out of date. Run \`pnpm run generate:extensions-catalog\`.`,
  );
  process.exit(1);
}
