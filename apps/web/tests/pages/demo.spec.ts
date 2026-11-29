import { expect, test, type Page } from "@playwright/test";

function watchStaticFailures(page: Page) {
  const failures: string[] = [];
  page.on("response", (response) => {
    const pathname = new URL(response.url()).pathname;
    if (
      response.status() >= 400 &&
      pathname.startsWith("/elip-intelligence-lab/")
    )
      failures.push(`${response.status()} ${pathname}`);
  });
  return failures;
}

test("GitHub Pages runs real Python, persists SQLite, and completes the core workflow without an API server", async ({
  page,
}) => {
  const apiRequests: string[] = [];
  const staticFailures = watchStaticFailures(page);
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.includes("/api/v1/"))
      apiRequests.push(request.url());
  });
  await page.goto("./");
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180000 });
  await expect(
    page.getByRole("heading", { name: /A career that evolves/ }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Career Memory", exact: true }).click();
  await page
    .getByLabel("Career instruction")
    .fill("I am open to remote or Bengaluru roles.");
  await page.getByRole("button", { name: "Preview update" }).click();
  await expect(
    page.getByRole("dialog").getByText("Newly eligible", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("dialog").getByText("remote + bengaluru", { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Confirm preference update" }).click();
  await expect(
    page.getByRole("heading", { name: "Remote · Bengaluru" }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180000 });
  await expect(
    page.getByRole("heading", { name: "Remote · Bengaluru" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Job Matches", exact: true }).click();
  await page.getByLabel("Temporary negative keyword").fill("frontend");
  await page.getByLabel("Negative preference strength").selectOption("hard");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(
    page.getByText(
      "Applied to these results only: exclude frontend. Saved preferences are unchanged.",
    ),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Clear context", exact: true })
    .click();
  await expect(page.getByLabel("Temporary negative keyword")).toHaveValue("");
  await expect(page.getByText(/Applied to these results only:/)).toHaveCount(0);
  await page
    .getByRole("button", { name: "Save job", exact: true })
    .first()
    .click();
  await expect(
    page.getByText("Opportunity saved to your application tracker."),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Application Tracker", exact: true })
    .click();
  await page.getByRole("button", { name: "Table view" }).click();
  await page.locator(".table-job").first().click();
  const drawer = page.getByRole("dialog");
  await drawer
    .getByLabel("Application stage", { exact: true })
    .selectOption("preparing");
  await expect(
    drawer.getByLabel("Application stage", { exact: true }),
  ).toHaveValue("preparing");
  await drawer
    .getByLabel("Application stage", { exact: true })
    .selectOption("applied");
  await expect(
    drawer.getByLabel("Application stage", { exact: true }),
  ).toHaveValue("applied");
  await drawer.getByRole("button", { name: "Close dialog" }).click();
  await page.getByRole("link", { name: "Insights", exact: true }).click();
  await page.getByRole("button", { name: "Preview & confirm" }).click();
  await page.getByRole("button", { name: "Confirm preference update" }).click();
  await expect(page.getByText("No suggestions to review")).toBeVisible();
  await page.getByRole("link", { name: "Evaluation Lab", exact: true }).click();
  await page
    .getByRole("button", { name: "Run evaluation", exact: true })
    .click();
  await expect(page.getByText("Same corpus. Three approaches.")).toBeVisible();
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export data", exact: true }).click();
  expect((await downloaded).suggestedFilename()).toBe(
    "career-data-export.json",
  );
  expect(apiRequests).toEqual([]);
  expect(staticFailures).toEqual([]);
});

test("Pages persists scoped chat and completes synthetic resume decisions and export", async ({
  page,
}) => {
  const apiRequests: string[] = [];
  const staticFailures = watchStaticFailures(page);
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.includes("/api/v1/"))
      apiRequests.push(request.url());
  });
  await page.goto("./chat/");
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180000 });
  await page
    .getByLabel("Career message")
    .fill("I am now open to remote or Bengaluru roles.");
  await page.getByRole("button", { name: "Propose memory update" }).click();
  await expect(page.locator(".conversation-draft")).toContainText(
    "Remote + Bengaluru",
  );
  await page.reload();
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180000 });
  await expect(page.locator(".conversation-draft")).toContainText(
    "Remote + Bengaluru",
  );
  await page.getByRole("button", { name: "Review match impact" }).click();
  await page.getByRole("button", { name: "Confirm preference update" }).click();
  await expect(page.locator(".chat-memory-rail")).toContainText(
    "Remote + Bengaluru",
  );
  await page.getByRole("link", { name: "Resume Review", exact: true }).click();
  await expect(page.getByLabel("Target opportunity")).toBeEnabled();
  await page
    .getByRole("button", { name: "Create review", exact: true })
    .click();
  await expect(page.locator(".resume-change")).toHaveCount(3);
  for (const changeId of ["summary", "skills", "benchmark"]) {
    await page
      .getByRole("button", { name: `Keep original ${changeId}` })
      .click();
    await expect(
      page.getByRole("button", { name: `Keep original ${changeId}` }),
    ).toBeDisabled();
    // Disabled also means "saving"; wait for the durable worker acknowledgement.
    const reviewed = ["summary", "skills", "benchmark"].indexOf(changeId) + 1;
    await expect(page.locator(".resume-review-header")).toContainText(
      `${reviewed} / 3 reviewed`,
    );
  }
  await page.reload();
  await expect(
    page.getByText("Python + SQLite ready · saved on this device"),
  ).toBeVisible({ timeout: 180000 });
  await expect(page.locator(".resume-review-header")).toContainText(
    "3 / 3 reviewed",
  );
  const downloaded = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Download reviewed Markdown" })
    .click();
  const artifact = await downloaded;
  expect(artifact.suggestedFilename()).toBe("reviewed-synthetic-resume.md");
  expect(await artifact.failure()).toBeNull();
  expect(apiRequests).toEqual([]);
  expect(staticFailures).toEqual([]);
});
