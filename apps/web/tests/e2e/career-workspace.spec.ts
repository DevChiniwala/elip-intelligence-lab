import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFile } from "node:fs/promises";
import path from "node:path";

test("career conversation persists a draft, previews, recalls and saves a real match", async ({
  page,
}) => {
  await page.request.post("/api/v1/demo/canonical");
  await page.goto("/chat");
  await page
    .getByLabel("Career message")
    .fill("I am now open to remote or Bengaluru roles.");
  await page.getByRole("button", { name: "Propose memory update" }).click();
  await expect(page.locator(".conversation-draft")).toContainText(
    "Remote + Bengaluru",
  );
  await expect(page.locator(".chat-memory-rail")).not.toContainText(
    "Remote + Bengaluru",
  );
  await page.reload();
  await expect(page.locator(".conversation-draft")).toContainText(
    "Remote + Bengaluru",
  );
  await expect(page.locator(".page-content")).toHaveCSS("opacity", "1");
  await page.screenshot({
    path: path.resolve("../../docs/screenshots/career-chat.png"),
    fullPage: true,
  });
  await page.getByRole("button", { name: "Review match impact" }).click();
  await expect(page.getByRole("dialog")).toContainText("Newly eligible");
  await page.getByRole("button", { name: "Confirm preference update" }).click();
  await expect(page.locator(".chat-memory-rail")).toContainText(
    "Remote + Bengaluru",
  );
  await expect(page.locator(".conversation-draft")).toContainText(
    "Saved through an explicit impact preview",
  );
  await page
    .getByRole("button", { name: "Recall memory", exact: true })
    .click();
  await page.getByRole("button", { name: "Recall saved memory" }).click();
  await expect(page.locator(".recall-snapshot")).toContainText(
    "Remote + Bengaluru",
  );
  await page
    .getByRole("button", { name: "This search only", exact: true })
    .click();
  await page.getByLabel("Career message").fill("Applied AI python backend");
  await page.getByLabel("Chat search negative keyword").fill("frontend");
  await page.getByLabel("Chat negative strength").selectOption("hard");
  await page.getByRole("button", { name: "Find opportunities" }).click();
  await expect(page.locator(".conversation-job").first()).toBeVisible();
  await expect(page.locator(".search-scope-note")).toContainText(
    "exclude frontend",
  );
  await page.getByRole("button", { name: "Inspect evidence" }).first().click();
  await expect(
    page.getByRole("region", { name: "Normalized job facts" }),
  ).toBeVisible();
  await expect(page.getByRole("dialog")).toContainText(
    "not hiring probability",
  );
  await page.getByRole("button", { name: "Close dialog" }).click();
  const save = page
    .getByRole("button", { name: "Save opportunity", exact: true })
    .first();
  await expect(save).toBeEnabled();
  await save.click();
  await expect(page.getByRole("status")).toContainText(
    "original recommendation context",
  );
  await page.reload();
  await expect(page.locator(".conversation-job")).toHaveCount(5);
  await expect(page.locator(".chat-memory-rail")).toContainText(
    "Remote + Bengaluru",
  );
});

test("resume review preserves facts, persists decisions and downloads reviewed content", async ({
  page,
}) => {
  await page.goto("/resume");
  await expect(page.getByLabel("Target opportunity")).toBeEnabled();
  await page.getByLabel("Target opportunity").selectOption("syn-001");
  await page
    .getByRole("button", { name: "Create review", exact: true })
    .click();
  await expect(page.locator(".resume-change")).toHaveCount(3);
  await expect(
    page.getByRole("button", { name: "Download reviewed Markdown" }),
  ).toBeDisabled();
  await page.getByRole("button", { name: "Keep original summary" }).click();
  await expect(page.locator(".resume-review-header")).toContainText(
    "1 / 3 reviewed",
  );
  await page.reload();
  await expect(page.locator(".resume-review-header")).toContainText(
    "1 / 3 reviewed",
  );
  await page.getByRole("button", { name: "Apply suggested skills" }).click();
  await expect(page.locator(".resume-review-header")).toContainText(
    "2 / 3 reviewed",
  );
  await page.getByRole("button", { name: "Apply suggested benchmark" }).click();
  await expect(page.locator(".resume-review-header")).toContainText(
    "3 / 3 reviewed",
  );
  const downloadPromise = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Download reviewed Markdown" })
    .click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("reviewed-synthetic-resume.md");
  expect(await download.failure()).toBeNull();
  const content = await readFile((await download.path())!, "utf8");
  expect(content).toContain("35 ms retrieval latency reduction");
  expect(content).toContain("offline synthetic benchmark");
  expect(content).not.toContain("Target role:");
  expect(content).not.toContain("react");
  const audit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(audit.violations).toEqual([]);
  await page.getByRole("button", { name: "Dismiss notification" }).click();
  await page.getByRole("heading", { level: 1 }).click();
  await page.screenshot({
    path: path.resolve("../../docs/screenshots/resume-review.png"),
    fullPage: true,
  });
});

test("new workspaces fit mobile and expose keyboard controls", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const route of ["/chat", "/resume"]) {
    await page.goto(route);
    await expect(page.locator("h1")).toBeVisible();
    await expect(page.locator(".skeleton-stack")).toHaveCount(0);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.keyboard.press("Tab");
    expect(await page.evaluate(() => document.activeElement?.tagName)).not.toBe(
      "BODY",
    );
  }
});
