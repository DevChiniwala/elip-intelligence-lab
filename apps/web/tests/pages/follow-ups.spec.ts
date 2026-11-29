import { expect, test } from "@playwright/test";

test("Pages confirms one interview, retries delivery and schedules a separate follow-up", async ({
  page,
}) => {
  const apiRequests: string[] = [],
    staticFailures: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.includes("/api/v1/"))
      apiRequests.push(request.url());
  });
  page.on("response", (response) => {
    if (
      response.status() >= 400 &&
      new URL(response.url()).pathname.startsWith("/elip-intelligence-lab/")
    )
      staticFailures.push(String(response.status()));
  });
  await page.goto("./applications/");
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180_000 });
  await page.getByRole("button", { name: "Table view", exact: true }).click();
  await page
    .getByRole("row")
    .filter({ hasText: "Applied AI Engineer" })
    .filter({ hasText: "Interviewing" })
    .locator(".table-job")
    .click();
  const panel = page.getByRole("region", { name: "Interviews and follow-ups" });
  await expect(panel.locator(".interview-meeting")).toHaveCount(1);
  await expect(panel).toContainText("confirm the interview outcome");
  await panel
    .getByRole("button", { name: "Mark completed", exact: true })
    .click();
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
  await page.reload();
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180_000 });
  await page.getByRole("button", { name: "Table view", exact: true }).click();
  await page
    .getByRole("row")
    .filter({ hasText: "Applied AI Engineer" })
    .filter({ hasText: "Interviewing" })
    .locator(".table-job")
    .click();
  await expect(page.locator(".interview-meeting")).toHaveCount(2);
  await expect(page.locator(".follow-up-request")).toHaveCount(1);
  await expect(page.locator(".follow-up-request")).toContainText("accepted");
  expect(apiRequests).toEqual([]);
  expect(staticFailures).toEqual([]);
});
