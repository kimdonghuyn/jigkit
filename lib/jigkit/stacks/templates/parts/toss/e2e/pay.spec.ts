import { expect, test } from "@playwright/test";

const funnel = (page: import("@playwright/test").Page) =>
  page.evaluate(() => JSON.parse(sessionStorage.getItem("funnel") ?? "[]"));

// Walks journeys/pay.md. Without Toss test keys in .env.local the widget cannot load, so only the first
// step runs: the page shows the amount and records its event. The real walk — Toss's test card, the
// return to /pay/success, the server confirm (pay.done) — needs the test keys (NEXT_PUBLIC_TOSS_CLIENT_KEY,
// TOSS_SECRET_KEY from developers.tosspayments.com) and is skipped until TOSS_E2E is set.
test("pay: the amount and the way to pay", async ({ page }) => {
  await page.goto("/pay?amount=12000&name=Bread&order=test-order-1");
  await expect(page.getByRole("heading", { name: "Pay" })).toBeVisible();
  await expect(page.getByText("12,000원")).toBeVisible();
  await expect.poll(() => funnel(page)).toContain("pay.pay");
});

test("pay: done, confirmed by the server", async ({ page }) => {
  test.skip(!process.env.TOSS_E2E, "needs Toss test keys and a hand on the test card (TOSS_E2E)");
  await page.goto("/pay?amount=1000&name=Test&order=test-order-2");
  // a person completes Toss's test payment; afterwards /pay/success confirms and records pay.done
  await expect.poll(() => funnel(page), { timeout: 120000 }).toContain("pay.done");
});
