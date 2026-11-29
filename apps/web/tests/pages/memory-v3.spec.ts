import { expect, test } from "@playwright/test";

test("Pages v3 recalls broader career context from persisted SQLite", async ({
  page,
}) => {
  test.setTimeout(240_000);
  const apiRequests: string[] = [];
  const failures: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.includes("/api/v1/"))
      apiRequests.push(request.url());
  });
  page.on("response", (response) => {
    if (
      response.status() >= 400 &&
      new URL(response.url()).pathname.startsWith("/elip-intelligence-lab/")
    )
      failures.push(String(response.status()));
  });
  await page.goto("./memory/");
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180_000 });
  await expect(page.locator(".career-knowledge")).toContainText(
    "467 curated concepts",
  );
  await page
    .getByLabel("Career instruction")
    .fill(
      "I built Orchid telemetry using Kubernetes and OpenTelemetry; I am learning Rust",
    );
  await page
    .getByRole("button", { name: "Preview update", exact: true })
    .click();
  await expect(page.getByRole("dialog")).toContainText("Orchid telemetry");
  await page.getByRole("button", { name: "Confirm preference update" }).click();
  await expect(page.locator(".knowledge-card")).toHaveCount(2);
  await page.getByLabel("Search career memory").fill("k8s");
  await page.getByRole("button", { name: "Find sources", exact: true }).click();
  await expect(page.locator(".recall-result")).toContainText(
    "Orchid telemetry",
  );
  await page.reload();
  await expect(page.locator(".knowledge-card")).toHaveCount(2, {
    timeout: 180_000,
  });
  await page.getByRole("link", { name: "Career Chat", exact: true }).click();
  await page
    .getByRole("button", { name: "New conversation", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Recall memory", exact: true })
    .click();
  await page
    .getByLabel("Career message")
    .fill("What did I build with Kubernetes?");
  await page
    .getByRole("button", { name: "Recall saved memory", exact: true })
    .click();
  await expect(page.locator(".memory-recall-results")).toContainText(
    "Orchid telemetry",
  );
  await page.getByRole("link", { name: "Job Matches", exact: true }).click();
  await expect(
    page.getByText("Synthetic corpus · 840 jobs", { exact: true }),
  ).toBeVisible();
  expect(apiRequests).toEqual([]);
  expect(failures).toEqual([]);
});
