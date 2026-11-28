import { mkdir } from "node:fs/promises";
import path from "node:path";
import { expect, test } from "@playwright/test";

test("capture actual running application screens", async ({ page }) => {
  test.setTimeout(60000);
  await page.request.post("/api/v1/demo/canonical");
  await page.request.post("/api/v1/evaluations/run");
  const directory = path.resolve(process.cwd(), "../../docs/screenshots");
  await mkdir(directory, { recursive: true });
  await page.setViewportSize({ width: 1440, height: 1000 });
  for (const [name, route] of [
    ["overview", "/"],
    ["memory", "/memory"],
    ["matches", "/matches"],
    ["tracker", "/applications"],
    ["insights", "/insights"],
    ["evaluation", "/evaluations"],
  ]) {
    await page.goto(route);
    await expect(page.locator("h1")).toBeVisible();
    await expect(page.locator(".skeleton-stack")).toHaveCount(0);
    await expect(page.locator(".page-content")).toHaveCSS("opacity", "1");
    await page.screenshot({
      path: path.join(directory, name + ".png"),
      fullPage: name !== "matches",
      animations: "disabled",
    });
  }
  await page.goto("/memory");
  await page
    .getByLabel("Career instruction")
    .fill("I am open to remote or Bengaluru roles.");
  await page.getByRole("button", { name: "Preview update" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.screenshot({
    path: path.join(directory, "impact-preview.png"),
    animations: "disabled",
  });
  await page.getByRole("button", { name: "Cancel preview" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.locator("h1")).toBeVisible();
  await expect(page.locator(".skeleton-stack")).toHaveCount(0);
  await page.screenshot({
    path: path.join(directory, "mobile.png"),
    fullPage: true,
    animations: "disabled",
  });
});
