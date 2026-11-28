import { expect, test } from "@playwright/test";

test("canonical memory → preview → tracker → confirmed feedback → evaluation", async ({
  page,
}) => {
  await page.goto("/settings");
  await page.getByRole("button", { name: "Load canonical demo" }).click();
  await expect(page.getByRole("status")).toContainText(
    "Canonical synthetic scenario loaded",
  );
  await page.getByRole("link", { name: "Career Memory", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Your career, remembered." }),
  ).toBeVisible();
  await page
    .getByLabel("Career instruction")
    .fill("I am now open to remote or Bengaluru roles.");
  await page.getByRole("button", { name: "Preview update" }).click();
  const preview = page.getByRole("dialog");
  await expect(
    preview.getByText("Newly eligible", { exact: true }),
  ).toBeVisible();
  await expect(
    preview.getByText("remote + bengaluru", { exact: true }),
  ).toBeVisible();
  await preview
    .getByRole("button", { name: "Confirm preference update" })
    .click();
  await expect(preview).not.toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Remote · Bengaluru" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Job Matches", exact: true }).click();
  await page
    .getByRole("button", { name: "Save job", exact: true })
    .first()
    .click();
  await expect(page.getByRole("status")).toContainText("Opportunity saved");
  await page
    .getByRole("link", { name: "Application Tracker", exact: true })
    .click();
  await page.getByRole("button", { name: "Table view" }).click();
  await page.locator(".table-job").first().click();
  const detail = page.getByRole("dialog");
  await detail
    .getByLabel("Application stage", { exact: true })
    .selectOption("preparing");
  await expect(
    detail.getByLabel("Application stage", { exact: true }),
  ).toHaveValue("preparing");
  await detail
    .getByLabel("Application stage", { exact: true })
    .selectOption("applied");
  await expect(
    detail.getByLabel("Application stage", { exact: true }),
  ).toHaveValue("applied");
  await detail
    .getByLabel("Application note")
    .fill("Synthetic interview preparation: discuss evaluation design.");
  await detail.getByRole("button", { name: "Add note", exact: true }).click();
  await expect(
    detail.getByText(
      "Synthetic interview preparation: discuss evaluation design.",
    ),
  ).toBeVisible();
  await detail.getByRole("button", { name: "Close dialog" }).click();
  await page.getByRole("link", { name: "Insights", exact: true }).click();
  await page.getByRole("button", { name: "Preview & confirm" }).click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Confirm preference update" })
    .click();
  await expect(page.getByText("No suggestions to review")).toBeVisible();
  await page.getByRole("link", { name: "Evaluation Lab", exact: true }).click();
  await page
    .getByRole("button", { name: "Run evaluation", exact: true })
    .click();
  await expect(page.getByText("Same corpus. Three approaches.")).toBeVisible();
  await expect(
    page.getByText("Temporal memory + personal reranking", { exact: true }),
  ).toBeVisible();
});

test("responsive navigation, no horizontal overflow and keyboard focus", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: /A career that evolves/ }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await page.getByRole("link", { name: "Career Memory", exact: true }).click();
  await expect(page.getByLabel("Career instruction")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await page.keyboard.press("Tab");
  expect(await page.evaluate(() => document.activeElement?.tagName)).not.toBe(
    "BODY",
  );
});
