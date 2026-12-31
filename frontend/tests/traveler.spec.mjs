import { randomUUID } from "node:crypto";
import { test, expect } from "@playwright/test";

const button = (page, name) => page.getByRole("button", { name, exact: true });
const privateNote = "Private wildlife request";

async function chitwan(page) {
  await page.goto("/#destinations/D02");
  await button(page, "Choose this destination").click();
  await page.locator(".budget input").fill("60000");
  await button(page, "Wildlife").click();
  await page.locator("textarea").fill(privateNote);
  await button(page, "Build itinerary").click();
  await expect(page.locator("article.day")).toHaveCount(3);
}

test("Back separates the built plan from edits and reload keeps only the route inputs", async ({ page }) => {
  await chitwan(page);
  await page.getByText("Edit trip", { exact: true }).click();
  await page.locator(".budget input").fill("62000");
  await button(page, "Wildlife").click();
  await page.goBack();
  await expect(page.locator(".request")).toContainText("60,000");
  await expect(page.locator(".request")).toContainText("Wildlife");
  await page.goForward();
  await expect(page.locator(".budget input")).toHaveValue("62000");
  await page.goBack();
  await button(page, "Use private car outbound").click();
  await expect(button(page, "Use outbound bus")).toBeVisible();
  expect(await page.evaluate(() => JSON.stringify(sessionStorage))).not.toContain(privateNote);
  await page.reload();
  await expect(button(page, "Use outbound bus")).toBeVisible();
  await expect(page.locator(".request")).toContainText("60,000");
  await expect(page.locator(".memo")).toHaveCount(0);
  await page.getByText("Nearby stops", { exact: true }).click();
  await expect(page.locator(".place-choice")).toBeVisible();
  await page.reload();
  await expect(page.locator(".place-choice")).toBeVisible();
  await page.getByText("Back to itinerary").click();
  await page.getByText("About us", { exact: true }).click();
  await expect(page).toHaveURL(/\/about$/);
  await page.goBack();
  await expect(button(page, "Use outbound bus")).toBeVisible();
  await page.getByText("Start over").click();
  await page.goBack();
  await expect(page.getByRole("heading", { name: /No itinerary/ })).toBeVisible();
});

test("recovery retries a failed rebuild and handles blocked storage", async ({ page }) => {
  await chitwan(page);
  await page.route("**/api/itineraries", (route) => route.abort(), { times: 1 });
  await page.reload();
  await button(page, "Try again").click();
  await expect(page.locator("article.day")).toHaveCount(3);
  await page.addInitScript(() => {
    Object.defineProperty(window, "sessionStorage", { get() { throw new Error("Disabled"); } });
  });
  await page.reload();
  await expect(page.getByRole("heading", { name: /No itinerary/ })).toBeVisible();
  await chitwan(page);
});

test("another tab can remove and re-save a plan without stale Saved labels", async ({ page, context }) => {
  const password = "Hike!51" + randomUUID();
  const email = "traveler-" + randomUUID() + "@example.com";
  await chitwan(page);
  await button(page, "Save plan").click();
  await button(page, "Create an account").click();
  const form = page.locator("dialog[open] form");
  for (const [field, value] of Object.entries({ name: "Traveler Test", email, password, confirm: password })) {
    await form.locator("[name=" + field + "]").fill(value);
  }
  await form.locator("button.primary").click();
  await expect(page.locator("nav .saved-nav")).toBeAttached();
  try {
    await expect(page.locator(".trip-saved")).toBeVisible();
    const other = await context.newPage();
    await other.goto("/#saved");
    other.once("dialog", (dialog) => dialog.accept());
    await button(other, "Remove").click();
    await expect(other.locator(".empty-trips")).toBeVisible();
    await expect(button(page, "Save plan")).toBeVisible();
    await button(page, "Save plan").click();
    await expect(button(other, "Remove")).toBeVisible();
    await page.reload();
    await expect(page.locator(".trip-saved")).toBeVisible();
  } finally {
    const response = await page.request.post("/api/auth/delete", {
      headers: { "X-TripSathi": "1", Origin: new URL(page.url()).origin },
      data: { current_password: password, confirm: "delete" },
    });
    expect(response.ok()).toBe(true);
  }
});

test("three days explains the requested trek and lets the traveler retry in one tap", async ({ page }) => {
  await page.goto("/#plan");
  await page.locator(".budget input").fill("130000");
  await button(page, "Trekking").click();
  await page.locator("textarea").fill("Langtang Valley");
  await button(page, "Find destinations").click();
  await expect(page.locator(".schedule-note")).toContainText("Langtang Valley");
  await expect(page.locator(".pick .rank").first()).toContainText("Alternative");
  const retry = page.waitForRequest("**/api/recommendations");
  await button(page, "Try 11 days").click();
  expect((await retry).postDataJSON()).toMatchObject({
    preferences: "Langtang Valley", party_size: 2, days: 11, interests: ["trekking"], budget_npr: 130000,
  });
  await expect(page.locator(".pick h2")).toContainText(["Langtang Valley"]);
  await expect(page.locator(".schedule-note")).toHaveCount(0);
});

test("failed transport changes keep the plan and show retry within reach", async ({ page }) => {
  await chitwan(page);
  await page.route("**/api/itineraries", (route) => route.abort(), { times: 1 });
  await button(page, "Use private car outbound").click();
  await expect(page.locator(".transport-choice [role=alert]")).toBeInViewport({ ratio: 1 });
  await expect(page.locator("article.day")).toHaveCount(3);
  await button(page, "Try again").click();
  await expect(button(page, "Use outbound bus")).toBeVisible();
  await expect(page.locator(".transport-choice [role=alert]")).toHaveCount(0);
});

test("phones download a small cover image", async ({ page }) => {
  await page.goto("/");
  const image = page.locator(".hero img");
  await image.evaluate((element) => element.decode());
  expect(await image.evaluate((element) => element.currentSrc)).toMatch(/hero-480\.webp$/);
  const size = await image.boundingBox();
  expect(size.height).toBeLessThan(size.width);
});

test("Explore keeps the search after viewing a destination", async ({ page }) => {
  await page.goto("/#destinations");
  const search = page.getByRole("searchbox");
  await search.fill("Langtang");
  await page.locator(".card").click();
  await expect(page.locator(".intro h1")).toContainText("Langtang");
  await page.goBack();
  await expect(search).toHaveValue("Langtang");
  await expect(page.locator(".card")).toHaveCount(1);
  await search.fill("absent place");
  await button(page, "Clear search").click();
  await expect(page.locator(".card")).toHaveCount(10);
});

test("service problems give travelers a useful next step", async ({ page }) => {
  await page.route("**/api/health", (route) => route.fulfill({
    status: 503, json: { api: "ok", database: "unavailable" },
  }), { times: 1 });
  await page.goto("/status");
  await expect(page.locator("main")).toContainText("Trip data is temporarily unavailable");
  await expect(page.locator("main")).not.toContainText(/credentials|PostgreSQL|FastAPI|Local setup/i);
  await page.route("**/api/health", (route) => route.abort(), { times: 1 });
  await button(page, "Check again").click();
  await expect(page.locator("main")).toContainText("Check your connection");
  await button(page, "Check again").click();
  await expect(page.locator("main")).toContainText("Both services are connected");
});
