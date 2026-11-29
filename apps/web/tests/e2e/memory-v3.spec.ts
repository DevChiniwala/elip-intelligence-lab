import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";

test("career context previews atomically, recalls sources across conversations, edits and deletes", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await page.request.post("/api/v1/demo/reset");
  await page.goto("/memory");
  await page
    .getByLabel("Career instruction")
    .fill(
      "I built Orchid telemetry using Kubernetes and OpenTelemetry; I am learning Rust",
    );
  await page
    .getByRole("button", { name: "Preview update", exact: true })
    .click();
  await expect(page.getByRole("dialog")).toContainText("Orchid telemetry");
  await expect(page.locator(".knowledge-card")).toHaveCount(0);
  await page
    .getByRole("button", { name: "Cancel preview", exact: true })
    .click();
  await expect(page.locator(".knowledge-card")).toHaveCount(0);
  await page
    .getByLabel("Career instruction")
    .fill(
      "I built Orchid telemetry using Kubernetes and OpenTelemetry; I am learning Rust",
    );
  await page
    .getByRole("button", { name: "Preview update", exact: true })
    .click();
  await page.getByRole("button", { name: "Confirm preference update" }).click();
  await expect(page.locator(".knowledge-card")).toHaveCount(2);
  await expect(
    page.locator(".knowledge-card").filter({ hasText: "Rust" }),
  ).toContainText("learning");
  await page.getByLabel("Search career memory").fill("k8s");
  await page.getByRole("button", { name: "Find sources", exact: true }).click();
  await expect(page.locator(".recall-result")).toContainText(
    "Orchid telemetry",
  );
  await expect(page.locator(".recall-result")).toContainText(
    "current confirmed",
  );
  await expect(page.locator(".recall-result .source-reference")).toContainText(
    "item:",
  );
  await page.getByRole("button", { name: "Dismiss notification" }).click();
  await page.screenshot({
    path: path.resolve("../../docs/screenshots/memory-v3.png"),
    fullPage: true,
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
  await page.reload();
  await expect(page.locator(".memory-recall-results")).toContainText(
    "Orchid telemetry",
  );
  await page.getByRole("link", { name: "Career Memory", exact: true }).click();
  const project = page
    .locator(".knowledge-card")
    .filter({ hasText: "Orchid telemetry" });
  await project
    .getByRole("button", { name: "Edit Orchid telemetry", exact: true })
    .click();
  await page
    .getByLabel("Your exact statement")
    .fill(
      "I built Orchid telemetry using Kubernetes, OpenTelemetry and Prometheus",
    );
  await page.getByRole("button", { name: "Preview career item" }).click();
  await expect(page.getByRole("dialog")).toContainText("Prometheus");
  await page.getByRole("button", { name: "Confirm preference update" }).click();
  await project
    .getByRole("button", { name: "History of Orchid telemetry", exact: true })
    .click();
  await expect(page.getByRole("dialog")).toContainText("Version 2");
  await expect(page.getByRole("dialog")).toContainText("Version 1");
  await page.getByRole("button", { name: "Close dialog", exact: true }).click();
  await project
    .getByRole("button", { name: "Delete Orchid telemetry", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Delete memory item", exact: true })
    .click();
  await expect(page.locator(".knowledge-card")).toHaveCount(1);
  await page.getByLabel("Search career memory").fill("Orchid");
  await page.getByRole("button", { name: "Find sources", exact: true }).click();
  await expect(
    page.getByText("No relevant memory found", { exact: true }),
  ).toBeVisible();
});

test("memory controls remain accessible on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/memory");
  await expect(page.locator(".career-knowledge")).toContainText(
    "467 curated concepts",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  const audit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(audit.violations).toEqual([]);
  await page
    .getByRole("button", { name: "Add career item", exact: true })
    .click();
  await expect(page.getByLabel("Item kind")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
});
