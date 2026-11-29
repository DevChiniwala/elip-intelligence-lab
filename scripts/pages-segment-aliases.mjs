// The observed static client requests dot-separated segment payloads. Some Next
// exports place those payloads in nested __next.* directories instead. Retain the
// original files and add exact-content aliases; no server rewrites are required.
import { copyFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const exported = path.join(root, ".local/pages-build/out");

export function prepareSegmentAliases() {
  const sources = [];
  function walk(directory) {
    for (const entry of readdirSync(directory, { withFileTypes: true })) {
      const absolute = path.join(directory, entry.name);
      if (entry.isDirectory()) walk(absolute);
      else if (entry.name.endsWith(".txt")) sources.push(absolute);
    }
  }
  walk(exported);
  let count = 0;
  for (const source of sources) {
    const parts = path.relative(exported, source).split(path.sep);
    const segment = parts.findIndex((part) => part.startsWith("__next."));
    if (segment < 0 || segment === parts.length - 1) continue;
    const target = path.resolve(exported, ...parts.slice(0, segment), parts.slice(segment).join("."));
    if (!target.startsWith(exported + path.sep)) throw new Error("Invalid segment alias destination");
    copyFileSync(source, target);
    count++;
  }
  console.log(`Prepared ${count} exact-content static segment aliases`);
  return count;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) prepareSegmentAliases();
