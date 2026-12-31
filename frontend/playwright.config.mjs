import { defineConfig } from "@playwright/test";

const port = Number(process.env.TRIPSATHI_TEST_PORT || 5173);

export default defineConfig({
  testDir: "./tests",
  outputDir: "../output/playwright/regression",
  use: {
    baseURL: "http://127.0.0.1:" + port,
    viewport: { width: 390, height: 844 },
    screenshot: "only-on-failure",
  },
});
