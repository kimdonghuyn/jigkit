import { expect, test } from "@playwright/test";

const funnel = (page: import("@playwright/test").Page) =>
  page.evaluate(() => JSON.parse(sessionStorage.getItem("funnel") ?? "[]"));

// Walks journeys/first-visit.md. Add a test like this for every journey you write.
test("first visit: home", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();

  // Events are recorded after hydration, which can come after the heading is visible.
  await expect.poll(() => funnel(page)).toEqual(["first-visit.home"]);
});
