import { defineConfig, devices } from "@playwright/test";

const port = 3100;
// `jk deploy --url <address>` sets JIGKIT_URL so the same journeys walk the live site; no local server then.
const live = process.env.JIGKIT_URL;

export default defineConfig({
  testDir: "./e2e",
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: "line",
  use: { baseURL: live ?? `http://localhost:${port}`, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // The production build, not `next dev`: dev compiles each page on first visit, which makes
  // timings depend on how busy the machine is. This also tests what users actually get.
  webServer: live ? undefined : {
    command: `npm run build && npm run start -- --port ${port}`,
    url: `http://localhost:${port}`,
    reuseExistingServer: !process.env.CI,
    timeout: 300_000,
  },
});
