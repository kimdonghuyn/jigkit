import { expect, test } from "@playwright/test";

const funnel = (page: import("@playwright/test").Page) =>
  page.evaluate(() => JSON.parse(sessionStorage.getItem("funnel") ?? "[]"));

// Walks journeys/sign-in.md. Without a real Supabase project (keys in .env.local) only the first step
// can run here: the page renders, records its event and refuses a bad address. The rest of the walk —
// the link in the mailbox, the callback, the account page — needs real keys and a test inbox; it is
// kept below, skipped until SUPABASE_E2E_EMAIL is set, so every step is still named in a test.
test("sign in: login", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expect.poll(() => funnel(page)).toContain("sign-in.login");
  await page.getByLabel("Email").fill("not-an-email");
  await page.getByRole("button", { name: "Send me a link" }).click();
  // the browser's own validation stops an address without "@"; we are still on the login step
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("sign in: sent, then account", async ({ page }) => {
  test.skip(!process.env.SUPABASE_E2E_EMAIL, "needs a real Supabase project and a test inbox (SUPABASE_E2E_EMAIL)");
  await page.goto("/login");
  await page.getByLabel("Email").fill(process.env.SUPABASE_E2E_EMAIL!);
  await page.getByRole("button", { name: "Send me a link" }).click();
  await expect.poll(() => funnel(page)).toContain("sign-in.sent");
  // a person (or an inbox API) opens the link; after /auth/callback the account page records sign-in.account
});
