import { pathToFileURL, fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import { writeFileSync, mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
process.chdir(fileURLToPath(new URL("../../", import.meta.url)));
const require = createRequire(
  new URL("../../apps/web/package.json", import.meta.url),
);
const { chromium } = require("playwright");
if (!process.env.REA_PACKAGE_ROOT || !process.env.CHROME_EXECUTABLE)
  throw new Error(
    "Set REA_PACKAGE_ROOT and CHROME_EXECUTABLE. See the evidence README.",
  );
const base =
  path.resolve(process.env.REA_PACKAGE_ROOT).replaceAll("\\", "/") + "/";
const manifest = JSON.parse(readFileSync(base + "package.json", "utf8"));
if (manifest.name !== "rea-agents" || manifest.version !== "6.10.1")
  throw new Error("This reviewed workflow requires rea-agents 6.10.1.");
const { Client } = await import(
  pathToFileURL(
    base + "node_modules/@modelcontextprotocol/client/dist/index.mjs",
  )
);
const { StdioClientTransport, getDefaultEnvironment } = await import(
  pathToFileURL(
    base + "node_modules/@modelcontextprotocol/client/dist/stdio.mjs",
  )
);
const privateRoot = path.resolve(
  process.env.PRIVATE_EVIDENCE_DIR ?? ".local/research-private",
);
mkdirSync(privateRoot, { recursive: true });
mkdirSync(path.join(privateRoot, "tmp"), { recursive: true });
mkdirSync("docs/evidence/elip-2026-11-28", { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.CHROME_EXECUTABLE,
  headless: true,
  args: [
    "--remote-debugging-address=127.0.0.1",
    "--remote-debugging-port=9227",
  ],
});
const client = new Client({ name: "elip-public-observer", version: "1.0.0" });
const transport = new StdioClientTransport({
  command: process.env.REA_NODE ?? process.execPath,
  args: [base + "scripts/rea.mjs", "--mcp"],
  env: {
    ...getDefaultEnvironment(),
    TEMP: privateRoot + "/tmp",
    TMP: privateRoot + "/tmp",
    REA_MCP_TOOL_FAMILIES: "browser",
  },
  stderr: "pipe",
});
const records = [];
try {
  await client.connect(transport);
  for (const [id, url] of [
    ["E-PUBLIC-01", "https://tryelip.ai/"],
    ["E-PUBLIC-02", "https://tsenta.com/"],
  ]) {
    const page = await browser.newPage({
      viewport: { width: 1280, height: 900 },
    });
    const started = performance.now();
    const response = await page.goto(url, {
      waitUntil: "load",
      timeout: 45000,
    });
    const origin = new URL(url).origin;
    if (new URL(page.url()).origin !== origin)
      throw new Error("Public page left the allowed origin; stopped.");
    const identitySession = await page.context().newCDPSession(page);
    const { targetInfo } = await identitySession.send("Target.getTargetInfo");
    await identitySession.detach();
    const targets = await client.callTool({
      name: "list_browser_targets",
      arguments: {
        cdp_endpoint: "http://127.0.0.1:9227",
        allowed_origins: [origin],
      },
    });
    writeFileSync(privateRoot + `/${id}-targets.json`, JSON.stringify(targets));
    const normalized = targets.structuredContent?.normalized_result;
    const targetRows = Array.isArray(normalized)
      ? normalized
      : (normalized?.targets ?? normalized?.pages ?? []);
    const target = targetRows.find(
      (t) => t.target_id === targetInfo.targetId && t.url === page.url(),
    );
    if (!target) throw new Error("No exact-origin REA target available");
    const capture = await client.callTool({
      name: "inspect_web_page",
      arguments: {
        cdp_endpoint: "http://127.0.0.1:9227",
        target_id: target.target_id ?? target.id,
        allowed_origins: [origin],
        observation_ms: 300,
        include_accessibility_text: false,
        include_console_text: false,
        include_json_body_shapes: false,
        include_websocket_shapes: false,
        include_storage_keys: false,
        include_storage_fingerprints: false,
        include_script_sources: false,
      },
    });
    writeFileSync(privateRoot + `/${id}-rea.json`, JSON.stringify(capture));
    if (capture.isError)
      throw new Error("REA page inspection returned a tool error");
    const facts = await page.evaluate(() => ({
      title: document.title,
      headings: [...document.querySelectorAll("h1")].map((n) => n.textContent),
      script_paths: [...document.querySelectorAll("script[src]")]
        .map((n) => {
          const u = new URL(n.src);
          return u.origin + u.pathname;
        })
        .slice(0, 30),
      navigation: performance
        .getEntriesByType("navigation")
        .map((n) => ({
          dom_content_loaded_ms: Math.round(n.domContentLoadedEventEnd),
          load_ms: Math.round(n.loadEventEnd),
          response_start_ms: Math.round(n.responseStart),
        })),
    }));
    await page
      .locator("h1")
      .first()
      .screenshot({
        path: `docs/evidence/elip-2026-11-28/${id.toLowerCase()}-heading.png`,
      });
    facts.script_paths = facts.script_paths.filter((url) =>
      url.startsWith(origin + "/_next/"),
    );
    records.push({
      evidence_id: id,
      observed_at: new Date().toISOString(),
      label: "observed_public_page",
      url: origin + new URL(page.url()).pathname,
      http_status: response.status(),
      browser: await browser.version(),
      rea_version: client.getServerVersion().version,
      rea_evidence_id: capture.structuredContent?.evidence_id ?? null,
      rea_sections: Object.keys(
        capture.structuredContent?.normalized_result ?? {},
      ),
      navigation_and_observation_ms: Math.round(performance.now() - started),
      ...facts,
      sanitization:
        "First-party framework-style paths only; no storage, cookies, bodies, console text, scripts or third-party identifiers published.",
      limitations: [
        "Single browser sample; navigation timing is not chat/recommendation latency.",
        "Marketing client assets do not establish authenticated-app or server technologies.",
        "REA raw evidence retained outside Git; only sanitized summary published.",
      ],
    });
    await page.close();
  }
  writeFileSync(
    "docs/evidence/elip-2026-11-28/public-browser-observations.json",
    JSON.stringify(records, null, 2) + "\n",
  );
  console.log(JSON.stringify(records, null, 2));
} finally {
  await client.close();
  await browser.close();
}
