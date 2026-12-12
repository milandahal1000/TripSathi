import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import App from "../App.jsx";
import DestinationCatalog from "./DestinationCatalog.jsx";

const start = {
  id: "base", name_en: "Base", district: "Kathmandu", latitude: "27.7", longitude: "85.3",
  tags: [], planning_months: [],
};
const park = { ...start, id: "days", name_en: "Park", planning_months: [4, 11] };
const lake = { ...start, id: "lake", name_en: "Lake", planning_months: [11] };
const page = (items) => ({ items, total: items.length, page: 1, total_pages: 1 });
const json = async (body, ok = true) => ({ ok, json: async () => body });
const button = (name) => screen.getByRole("button", { name });
const click = (name) => fireEvent.click(button(name));
const change = (name, value) => fireEvent.change(screen.getByLabelText(name), { target: { value } });

afterEach(() => {
  vi.unstubAllGlobals();
  window.location.hash = "";
});

it("keeps an Explore start and stops through sign-in and submits directly to generation", async () => {
  const preferences = { trip_days: 2, travel_month: 11, budget_min_npr: "0",
    budget_max_npr: "50000", interests: ["nature", "nature"] };
  const fetch = vi.fn((url) => {
    const { pathname, searchParams } = new URL(url);
    if (pathname.endsWith("/destinations")) {
      return json(page(searchParams.get("planning_only") ? [park, lake] : [start]));
    }
    if (pathname.endsWith("/destinations/lake")) return json(lake);
    if (pathname.endsWith("/auth/login")) return json({ access_token: "fixture" });
    if (pathname.endsWith("/auth/me")) return json({ display_name: "Asha", travel_preferences: preferences });
    return json({ detail: "Test route unavailable" }, false);
  });
  vi.stubGlobal("fetch", fetch);
  render(<App />);
  await screen.findByText("No confirmed months for a visit.");
  expect(screen.queryByRole("button", { name: "Include Base in itinerary" })).toBeNull();
  click("Start trip at Base");
  await screen.findByText("Park");
  click("Include Park in itinerary");
  click("View details for Lake");
  await screen.findByText("Source and notes");
  click("Include Lake in itinerary");
  click("Sign in to plan itinerary");
  const dialog = within(screen.getByRole("dialog"));
  change("Email or phone number", "qa@example.test");
  change("Password", "Fixture#5");
  fireEvent.click(dialog.getByRole("button", { name: "Sign in" }));
  await screen.findByText("Plan your Nepal trip");
  expect(screen.getByLabelText("Starting point").value).toBe("Base");
  expect(screen.getByRole("option", { name: "March" }).disabled).toBe(true);
  expect(screen.getByRole("option", { name: "April" }).disabled).toBe(false);
  expect(screen.getByLabelText("Trip days").max).toBe("31");
  change("Daily allowance (NPR)", "2500");
  change("Park", "60");
  change("Lake", "40");
  click("Generate itinerary");
  await screen.findByText("Test route unavailable");
  const [url, request] = fetch.mock.calls.at(-1);
  expect(url).toMatch(/itineraries\/generate$/);
  expect(request.headers.Authorization).toBe("Bearer fixture");
  expect(JSON.parse(request.body)).toEqual({
    profile: preferences, origin: [85.3, 27.7], daily_limit_minutes: 480, daily_allowance_npr: "2500",
    visits: [{ destination_id: "days", visit_minutes: 60 }, { destination_id: "lake", visit_minutes: 40 }],
  });
  expect(fetch.mock.calls.some(([url]) => url.includes("/recommendations"))).toBe(false);
  click(/Back to destinations/);
  expect(screen.getByText("2 of 20 stops selected")).toBeTruthy();
  click("Sign out");
  expect(screen.queryByText("2 of 20 stops selected")).toBeNull();
});

it("retains stops across pages and filtering and allows removal from empty results", async () => {
  vi.stubGlobal("fetch", vi.fn((url) => {
    const params = new URL(url).searchParams;
    if (params.get("q")) return json(page([]));
    const number = Number(params.get("page"));
    return json({ ...page(number === 1 ? [park] : [lake]), page: number, total_pages: 2 });
  }));
  render(<DestinationCatalog />);
  await screen.findByText("Park");
  click("Include Park in itinerary");
  click(/Next/);
  await screen.findByText("Lake");
  click("Include Lake in itinerary");
  fireEvent.change(screen.getByRole("textbox", { name: "Search destinations" }), { target: { value: "No matches" } });
  click(/Apply filters/);
  await screen.findByText(/No destinations match/);
  click("Remove Park from itinerary");
  expect(screen.getByText("1 of 20 stops selected")).toBeTruthy();
  click("Remove Lake from itinerary");
  expect(screen.queryByRole("region", { name: "Your itinerary stops" })).toBeNull();
});

it("limits the selection to twenty unique destinations and frees a place on removal", async () => {
  const items = Array.from({ length: 21 }, (_, index) => ({
    ...park, name_en: "Stop " + index, id: String(index),
  }));
  vi.stubGlobal("fetch", vi.fn(() => json(page(items))));
  render(<DestinationCatalog />);
  await screen.findByText("Stop 0");
  const actions = screen.getAllByRole("button", { name: /Include Stop/ });
  for (const item of actions.slice(0, 20)) fireEvent.click(item);
  expect(actions[20].disabled).toBe(true);
  fireEvent.click(actions[0]);
  expect(actions[20].disabled).toBe(false);
  fireEvent.click(actions[20]);
  expect(screen.getByText("20 of 20 stops selected")).toBeTruthy();
});
