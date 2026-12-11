import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import ItineraryBuilder from "./ItineraryBuilder.jsx";

vi.mock("../components/ItineraryMap.jsx", () => ({ default: () => <div>Map fixture</div> }));
afterEach(() => vi.unstubAllGlobals());

const selected = [
  { destination_id: "D1", name: "Stop one" },
  { destination_id: "D2", name: "Stop two" },
];
const profile = {
  trip_days: 2,
  travel_month: 4,
  budget_min_npr: "100",
  budget_max_npr: "2000",
  interests: ["nature"],
};
const stop = {
  destination_id: "D1",
  name: "Stop one",
  travel_minutes: 0,
  visit_minutes: 45,
  distance_metres: 0,
  duration_source: "traveler",
};
const day = {
  number: 1,
  stops: [stop],
  travel_minutes: 0,
  visit_minutes: 45,
  distance_metres: 0,
  estimated_cost_npr: "900",
  start: [85, 27],
  route_line: [],
};
const plan = {
  status: "partial",
  days: [day, { ...day, number: 2, stops: [], visit_minutes: 0 }],
  unassigned: [{ destination_id: "D2", name: "Stop two", reason: "No available driving route." }],
  original_budget_npr: "2000",
  estimated_total_npr: "1800",
  daily_limit_minutes: 480,
  expense_assumption:
    "Your daily allowance covers food, lodging, transport and fees on every trip day.",
  routing_messages: ["Driving routes are unavailable."],
  total_distance_metres: 0,
  total_visit_minutes: 45,
  total_travel_minutes: 0,
};
const kathmandu = {
  id: "geonames-1283240",
  name: "Kathmandu",
  area: "Kathmandu",
  coordinates: [85.3206, 27.70169],
  exact_match: true,
};
const response = (data) => ({ ok: true, json: async () => data });

it("sends selected visits with trip assumptions, explains partial results and clears stale totals on edits", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(response([kathmandu]))
    .mockResolvedValueOnce(response(plan));
  vi.stubGlobal("fetch", fetcher);
  render(
    <ItineraryBuilder selected={selected} profile={{ ...profile, travel_month: null }} token="fixture" onBack={() => {}} />,
  );
  const month = screen.getByLabelText("Travel month for itinerary");
  expect(month.validity.valueMissing).toBe(true);
  fireEvent.change(month, { target: { value: "4" } });
  fireEvent.change(screen.getByLabelText("Starting point"), { target: { value: "kathmandu" } });
  fireEvent.change(screen.getByLabelText("Daily allowance (NPR)"), { target: { value: "900" } });
  fireEvent.change(screen.getByLabelText("Stop one"), { target: { value: "45" } });
  fireEvent.click(screen.getByRole("button", { name: "Generate itinerary" }));
  expect(await screen.findByRole("heading", { name: "Your itinerary" })).toBeTruthy();
  const [url, request] = fetcher.mock.calls[1];
  expect(url).toMatch(/itineraries\/generate$/);
  expect(request.headers.Authorization).toBe("Bearer fixture");
  expect(JSON.parse(request.body)).toEqual({
    profile,
    origin: kathmandu.coordinates,
    daily_limit_minutes: 480,
    daily_allowance_npr: "900",
    visits: [
      { destination_id: "D1", visit_minutes: 45 },
      { destination_id: "D2", visit_minutes: null },
    ],
  });
  expect(screen.getByText("Some selected stops fit.")).toBeTruthy();
  expect(screen.getByText("NPR 1,800")).toBeTruthy();
  expect(screen.getByText(/fees on every trip day/)).toBeTruthy();
  expect(screen.getByText(/No available driving route/)).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Hours per day"), { target: { value: "6" } });
  expect(screen.queryByRole("heading", { name: "Your itinerary" })).toBeNull();
});

it("requires a choice for ambiguous names and sends the chosen location", async () => {
  const options = [
    { ...kathmandu, id: "a", name: "Bhojpur", area: "Banke", coordinates: [81, 28] },
    { ...kathmandu, id: "b", name: "Bhojpur", area: "Bhojpur", coordinates: [87, 27] },
  ];
  const fetcher = vi.fn((url) =>
    Promise.resolve(
      url.includes("starting-places")
        ? response(options)
        : { ok: false, json: async () => ({ detail: "Catalog has changed." }) },
    ),
  );
  vi.stubGlobal("fetch", fetcher);
  render(
    <ItineraryBuilder selected={selected} profile={profile} token="fixture" onBack={() => {}} />,
  );
  fireEvent.change(screen.getByLabelText("Starting point"), { target: { value: "Bhojpur" } });
  fireEvent.change(screen.getByLabelText("Daily allowance (NPR)"), { target: { value: "900" } });
  fireEvent.click(screen.getByRole("button", { name: "Generate itinerary" }));
  expect((await screen.findByRole("alert")).textContent).toMatch(
    /Choose a matching starting point/,
  );
  expect(fetcher.mock.calls.every(([url]) => url.includes("starting-places"))).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: /Bhojpur Banke/ }));
  fireEvent.click(screen.getByRole("button", { name: "Generate itinerary" }));
  expect((await screen.findByRole("alert")).textContent).toBe("Catalog has changed.");
  expect(JSON.parse(fetcher.mock.calls.at(-1)[1].body).origin).toEqual([81, 28]);
});

it("clears the chosen origin when edited and explains an unknown name", async () => {
  const fetcher = vi.fn((url) =>
    Promise.resolve(response(url.includes("Kath") ? [kathmandu] : [])),
  );
  vi.stubGlobal("fetch", fetcher);
  render(
    <ItineraryBuilder selected={selected} profile={profile} token="fixture" onBack={() => {}} />,
  );
  const input = screen.getByLabelText("Starting point");
  fireEvent.change(input, { target: { value: "Kath" } });
  fireEvent.click(await screen.findByRole("button", { name: /Kathmandu Kathmandu/ }));
  fireEvent.change(input, { target: { value: "Unknown place" } });
  fireEvent.change(screen.getByLabelText("Daily allowance (NPR)"), { target: { value: "900" } });
  fireEvent.click(screen.getByRole("button", { name: "Generate itinerary" }));
  expect((await screen.findByRole("alert")).textContent).toMatch(/No matching starting point/);
  expect(fetcher.mock.calls.every(([url]) => url.includes("starting-places"))).toBe(true);
});
