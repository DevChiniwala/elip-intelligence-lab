import { expect, test } from "@playwright/test";

test("temporary keyword exclusion is applied and cleared without changing memory", async ({
  page,
}) => {
  await page.request.post("/api/v1/demo/canonical");
  const before = await (await page.request.get("/api/v1/preferences")).json();
  await page.goto("/matches");
  await expect(page.locator(".skeleton-stack")).toHaveCount(0);
  await page.getByLabel("Temporary negative keyword").fill("frontend");
  await page.getByLabel("Negative preference strength").selectOption("hard");
  const searched = page.waitForResponse(
    (response) =>
      response.url().includes("/matches/search") &&
      response.request().method() === "POST" &&
      response.request().postDataJSON().context?.exclusions?.length === 1,
  );
  await page.getByRole("button", { name: "Search", exact: true }).click();
  const result = await (await searched).json();
  expect(
    result.excluded.some((row: { reasons: string[] }) =>
      row.reasons.includes("conflict:search_context:excluded_term:frontend"),
    ),
  ).toBe(true);
  expect(
    result.results.every(
      (row: { job: { description: string } }) =>
        !row.job.description.toLowerCase().includes("frontend"),
    ),
  ).toBe(true);
  expect(await (await page.request.get("/api/v1/preferences")).json()).toEqual(
    before,
  );
  await page
    .getByRole("button", { name: "Clear context", exact: true })
    .click();
  await expect(page.getByLabel("Temporary negative keyword")).toHaveValue("");
  await page.reload();
  await expect(page.getByLabel("Temporary negative keyword")).toHaveValue("");
  expect(await (await page.request.get("/api/v1/preferences")).json()).toEqual(
    before,
  );
});
