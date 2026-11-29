import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { prepareSegmentAliases } from "./pages-segment-aliases.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const web = path.join(root, "apps/web");
const target = path.join(root, ".local/pages-build");
if (!target.startsWith(path.join(root, ".local") + path.sep)) throw new Error("Unsafe build staging directory");
if (existsSync(target)) rmSync(target, { recursive: true, force: true });
mkdirSync(target, { recursive: true });
for (const name of ["src", "public", "package.json", "package-lock.json", "next.config.ts", "tsconfig.json", "postcss.config.mjs", "next-env.d.ts"]) {
  cpSync(path.join(web, name), path.join(target, name), { recursive: true });
}
// Pages has no server routes. The same UI calls a serialized Python ASGI worker.
const stagedApi = path.resolve(target, "src/app/api");
if (!stagedApi.startsWith(target + path.sep)) throw new Error("Unsafe staged API path");
rmSync(stagedApi, { recursive: true });
const dynamicPage = path.resolve(target, "src/app/[section]");
if (!dynamicPage.startsWith(target + path.sep)) throw new Error("Unsafe staged route path");
rmSync(dynamicPage, { recursive: true });
for (const section of ["chat", "memory", "matches", "applications", "insights", "resume", "evaluations", "settings"]) {
  const directory = path.join(target, "src/app", section);
  mkdirSync(directory, { recursive: true });
  writeFileSync(path.join(directory, "page.tsx"), `import { Workbench } from "@/components/workbench";\nexport default function Page() { return <Workbench section="${section}"/>; }\n`);
}
symlinkSync(path.join(web, "node_modules"), path.join(target, "node_modules"), process.platform === "win32" ? "junction" : "dir");
writeFileSync(path.join(target, "public/openapi.json"), readFileSync(path.join(root, "docs/openapi.json")));
writeFileSync(path.join(target, "public/deployment.json"), JSON.stringify({ source_commit: process.env.GITHUB_SHA ?? null, runtime: "browser-python", storage: "SQLite persisted in IndexedDB", transport: "in-browser ASGI" }, null, 2));
const result = spawnSync(process.execPath, [path.join(web, "node_modules/next/dist/bin/next"), "build", "--webpack"], { cwd: target, env: { ...process.env, NEXT_PUBLIC_RUNTIME: "browser", NEXT_PUBLIC_BASE_PATH: "/elip-intelligence-lab" }, stdio: "inherit" });
if (result.status !== 0) process.exit(result.status ?? 1);
writeFileSync(path.join(target, "out/.nojekyll"), "");
prepareSegmentAliases();
console.log(`GitHub Pages artifact: ${path.join(target, "out")}`);
