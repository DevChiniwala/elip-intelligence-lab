import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("failed optimistic stage update rolls back to the stored state", async ({
  page,
}) => {
  await page.request.post("/api/v1/demo/canonical");
  await page.goto("/applications");
  await page.getByRole("button", { name: "Table view" }).click();
  const row = page
    .getByRole("row")
    .filter({ hasText: "Backend Engineer" })
    .filter({ hasText: "Saved" })
    .first();
  await row.getByRole("button").click();
  await page.route("**/applications/*/transition", (route) =>
    route.fulfill({
      status: 409,
      contentType: "application/json",
      body: JSON.stringify({
        error: {
          code: "application_conflict",
          message: "The application changed. Refresh before updating it.",
        },
      }),
    }),
  );
  await page
    .getByLabel("Application stage", { exact: true })
    .selectOption("preparing");
  await expect(page.getByRole("alert")).toContainText(
    "The application changed",
  );
  await expect(
    page.getByLabel("Application stage", { exact: true }),
  ).toHaveValue("saved");
  await page.getByRole("button", { name: "Close dialog" }).click();
  await expect(row).toContainText("Saved");
});

test("main routes have no critical WCAG A/AA violations", async ({ page }) => {
  test.setTimeout(60000);
  const violations: object[] = [];
  await page.request.post("/api/v1/demo/canonical");
  for (const route of [
    "/",
    "/memory",
    "/chat",
    "/resume",
    "/matches",
    "/applications",
    "/insights",
    "/evaluations",
    "/settings",
  ]) {
    await page.goto(route);
    await expect(page.locator("h1")).toBeVisible();
    await expect(page.locator(".skeleton-stack")).toHaveCount(0);
    await expect(page.locator(".page-content")).toHaveCSS("opacity", "1");
    const audit = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    violations.push(
      ...audit.violations.map((v) => ({
        route,
        id: v.id,
        nodes: v.nodes.map((n) => ({
          target: n.target,
          summary: n.failureSummary,
        })),
      })),
    );
  }
  expect(violations).toEqual([]);
});
