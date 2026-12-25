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
  await expect(page.getByText("Corporate bond analytics")).toBeVisible();
});
