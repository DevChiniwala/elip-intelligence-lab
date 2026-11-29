import { defineConfig, devices } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/pages",
  outputDir: "./test-results/pages",
  workers: 1,
  retries: 0,
  timeout: 240000,
  expect: { timeout: 30000 },
  use: {
    baseURL:
      process.env.PAGES_URL ?? "http://127.0.0.1:8770/elip-intelligence-lab/",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE }
      : {},
  },
  projects: [{ name: "pages-chromium", use: { ...devices["Desktop Chrome"] } }],
  ...(process.env.PAGES_URL
    ? {}
    : {
        webServer: {
          command: "python ../../scripts/serve-pages.py",
          url: "http://127.0.0.1:8770/elip-intelligence-lab/",
          reuseExistingServer: !process.env.CI,
        },
      }),
});
