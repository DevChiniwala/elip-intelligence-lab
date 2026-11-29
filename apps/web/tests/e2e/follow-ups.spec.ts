import { expect, test, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";

test.use({ timezoneId: "Asia/Kolkata" });

async function openInterview(page: Page) {
  await page.goto("/applications");
  await page.getByRole("button", { name: "Table view", exact: true }).click();
  await page
    .getByRole("row")
    .filter({ hasText: "Applied AI Engineer" })
    .filter({ hasText: "Interviewing" })
    .locator(".table-job")
    .click();
  const panel = page.getByRole("region", { name: "Interviews and follow-ups" });
  await expect(panel).toContainText("Time passed");
  return panel;
}

test("follow-up after one interview survives failed delivery, retry, hiring-team acceptance and reload", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await page.request.post("/api/v1/demo/canonical");
  const before = await (await page.request.get("/api/v1/preferences")).json();
  const panel = await openInterview(page);
  await expect(panel.locator(".interview-meeting")).toHaveCount(1);
  await expect(
    panel.getByRole("button", { name: "Request follow-up", exact: true }),
  ).toHaveCount(0);
  await panel
    .getByRole("button", { name: "Mark completed", exact: true })
    .click();
  await expect(
    panel.getByRole("button", { name: "Request follow-up", exact: true }),
  ).toBeVisible();
  await panel
    .getByLabel("Message to the demo hiring team (optional)")
    .fill("Discuss the next infrastructure interview round.");
  await panel.getByText("Demo delivery controls", { exact: true }).click();
  await panel
    .getByLabel("Next delivery attempt")
    .selectOption("temporary_failure");
  await panel
    .getByRole("button", { name: "Request follow-up", exact: true })
    .click();
  await expect(panel.locator(".delivery-status")).toContainText(
    "delivery failed",
  );
  await expect(panel.locator(".follow-up-request")).toHaveCount(1);
  await expect(panel).toContainText(/Asia\/(Calcutta|Kolkata)/);
  await page.getByRole("button", { name: "Close dialog", exact: true }).click();
  await page.getByRole("button", { name: "Dismiss notification" }).click();
  await page
    .getByRole("row")
    .filter({ hasText: "Applied AI Engineer" })
    .filter({ hasText: "Interviewing" })
    .locator(".table-job")
    .click();
  await panel.scrollIntoViewIfNeeded();
  await page.screenshot({
    path: path.resolve("../../docs/screenshots/follow-up.png"),
  });
  await panel
    .getByRole("button", { name: "Retry delivery", exact: true })
    .click();
  await expect(panel.locator(".delivery-status")).toContainText(
    "Delivered to the demo hiring-team inbox",
  );
  await panel.locator(".inline-demo-inbox > summary").click();
  await panel
    .getByRole("button", { name: "Accept proposed time", exact: true })
    .click();
  await expect(panel.locator(".interview-meeting")).toHaveCount(2);
  await expect(panel.locator(".follow-up-request .tag")).toContainText(
    "accepted",
  );
  await expect(panel).toContainText("The previous interview is unchanged");
  const after = await (await page.request.get("/api/v1/preferences")).json();
  expect(after).toEqual(before);
  await page.reload();
  await page.getByRole("button", { name: "Table view", exact: true }).click();
  await page
    .getByRole("row")
    .filter({ hasText: "Applied AI Engineer" })
    .filter({ hasText: "Interviewing" })
    .locator(".table-job")
    .click();
  await expect(page.locator(".interview-meeting")).toHaveCount(2);
  await expect(page.locator(".follow-up-request")).toContainText("accepted");
});

test("an uncertain save is reconciled after reload instead of submitting duplicate introductions", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await page.request.post("/api/v1/demo/canonical");
  const panel = await openInterview(page);
  await panel
    .getByRole("button", { name: "Mark completed", exact: true })
    .click();
  let blockLookup = false,
    posts = 0;
  await page.route("**/follow-up-requests/by-key/*", async (route) => {
    if (blockLookup)
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({
          error: {
            code: "temporary_read_failure",
            message: "Synthetic read failure",
            retryable: true,
          },
        }),
      });
    else await route.continue();
  });
  await page.route("**/applications/*/follow-up-requests", async (route) => {
    if (route.request().method() !== "POST") {
      await route.continue();
      return;
    }
    posts++;
    await route.fetch(); // Real backend commits successfully; the client loses the response.
    blockLookup = true;
    await route.abort("failed");
  });
  await panel
    .getByRole("button", { name: "Request follow-up", exact: true })
    .click();
  await expect(panel.locator(".follow-up-recovery")).toBeVisible();
  for (let attempt = 0; attempt < 2; attempt++) {
    await panel
      .getByRole("button", { name: "Retry same request", exact: true })
      .click();
    await expect(
      panel.getByRole("button", { name: "Retry same request", exact: true }),
    ).toBeEnabled();
  }
  expect(posts).toBe(1);
  await page.reload();
  await page.getByRole("button", { name: "Table view", exact: true }).click();
  await page
    .getByRole("row")
    .filter({ hasText: "Applied AI Engineer" })
    .filter({ hasText: "Interviewing" })
    .locator(".table-job")
    .click();
  await expect(page.locator(".follow-up-recovery")).toBeVisible();
  blockLookup = false;
  await page
    .getByRole("button", { name: "Check saved request", exact: true })
    .click();
  await expect(page.locator(".follow-up-recovery")).toHaveCount(0);
  await expect(page.locator(".follow-up-request")).toHaveCount(1);
  await expect(page.getByRole("status")).toContainText(
    "No duplicate request was created",
  );
});

test("follow-up controls fit mobile and expose accessible labels", async ({
  page,
}) => {
  await page.request.post("/api/v1/demo/canonical");
  await page.setViewportSize({ width: 390, height: 844 });
  const panel = await openInterview(page);
  await panel
    .getByRole("button", { name: "Mark completed", exact: true })
    .click();
  await expect(panel.getByLabel("Proposed follow-up time")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  const audit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(audit.violations).toEqual([]);
});

test("a candidate can record the first interview and request a follow-up without relying on the seeded meeting", async ({
  page,
}) => {
  await page.request.post("/api/v1/demo/canonical");
  await page.goto("/applications");
  await page.getByRole("button", { name: "Table view", exact: true }).click();
  await page
    .getByRole("row")
    .filter({ hasText: "Applied AI Engineer" })
    .filter({ has: page.getByRole("cell", { name: "Applied", exact: true }) })
    .locator(".table-job")
    .click();
  const panel = page.getByRole("region", { name: "Interviews and follow-ups" });
  await expect(panel.locator(".interview-meeting")).toHaveCount(0);
  await panel
    .getByRole("button", { name: "Record an interview", exact: true })
    .click();
  await panel
    .getByRole("combobox", { name: "Interview outcome", exact: true })
    .selectOption("completed");
  await panel
    .getByRole("button", { name: "Save interview record", exact: true })
    .click();
  await expect(panel.locator(".interview-meeting")).toHaveCount(1);
  await expect(panel.locator(".interview-meeting")).toContainText("Completed");
  await panel
    .getByRole("button", { name: "Request follow-up", exact: true })
    .click();
  await expect(panel.locator(".delivery-status")).toContainText(
    "Delivered to the demo hiring-team inbox",
  );
  await expect(panel.locator(".follow-up-request")).toHaveCount(1);
});
