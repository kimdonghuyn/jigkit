import { expect, test } from "@playwright/test";

const funnel = (page: import("@playwright/test").Page) =>
  page.evaluate(() => JSON.parse(sessionStorage.getItem("funnel") ?? "[]"));

// Walks journeys/purchase.md step by step and checks every funnel event fired, in order.
test("first purchase: browse → product → checkout → confirmed", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Stoneware mug" }).click();

  await expect(page.getByRole("heading", { name: "Stoneware mug" })).toBeVisible();
  await page.getByRole("link", { name: "Add to cart" }).click();

  await expect(page.getByRole("heading", { name: "Checkout" })).toBeVisible();
  await page.getByRole("button", { name: /^Pay/ }).click();

  await expect(page.getByRole("heading", { name: /^Order #\d+$/ })).toBeVisible();

  // Events are recorded after hydration, which can come after the heading is visible.
  await expect.poll(() => funnel(page)).toEqual([
    "purchase.browse",
    "purchase.product",
    "purchase.checkout",
    "purchase.confirmed",
  ]);
});
