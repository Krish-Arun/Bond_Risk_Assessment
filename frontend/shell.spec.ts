import { expect, test } from "@playwright/test";
test("workspace navigation and connection", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("API & database connected")).toBeVisible();
  await page.getByLabel("Toggle sidebar").click();
  await page.getByLabel("Switch theme").click();
  await page.reload();
  await expect(page.locator(".dark")).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.getByLabel("Open navigation").click();
  await page.getByRole("dialog").getByText("Bond Explorer").click();
  await expect(
    page.getByRole("heading", { name: "Bond Explorer" }),
  ).toBeVisible();
  await page.getByText("Return to overview").click();
  await expect(page.getByText("Market overview")).toBeVisible();
});

test("market drilldowns and historical performance", async ({ page }) => {
  test.setTimeout(45000);
  page.setDefaultTimeout(9000);
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.locator("canvas")).toHaveCount(4, { timeout: 20000 });
  await page.screenshot({ path: "../.local/overview.png", fullPage: true });
  await page.getByRole("link", { name: /Average spread/ }).click();
  await expect(page.getByText("157 securities")).toBeVisible();
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page).toHaveURL(/page=2/);
  await page.getByRole("button", { name: "Reset" }).click();
  await page.getByLabel("Rating", { exact: true }).selectOption("AAA");
  await page.getByRole("button", { name: "Apply" }).click();
  await expect(page.getByText("18 securities")).toBeVisible();
  await page.locator("tbody a").first().click();
  await expect(page.getByText(/Trade observations \(9/)).toBeVisible({
    timeout: 15000,
  });
  await page.getByLabel("Performance").selectOption("spread_bps");
  await expect(page.getByRole("img", { name: "Credit spread" })).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.getByLabel("Global bond search").fill("INDEMO000001");
  await page.getByLabel("Global bond search").press("Enter");
  await expect(page.locator("tbody a")).toHaveCount(1);
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(375);
  expect(errors).toEqual([]);
});
