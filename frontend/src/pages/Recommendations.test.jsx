import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import Recommendations from "./Recommendations.jsx";

afterEach(() => vi.unstubAllGlobals());

const session = { token: "test-token" };
function preferences() {
  fireEvent.change(screen.getByLabelText("Maximum budget (NPR)"), { target: { value: "10000" } });
  fireEvent.change(screen.getByLabelText("Travel month (optional)"), { target: { value: "4" } });
}
it("sends normalized repeated interests to the authenticated API and explains each match", async () => {
  const data = {
    travel_month: 4, season: "dry", original_cap_npr: "10000", effective_cap_npr: "12000",
    budget_relaxed: true, candidates_before_budget: 1, destinations_with_cost_and_suitable_month: 1,
    results: [{
      destination_id: "TEST", name: "Example lake", score: 0.8, estimated_trip_cost_npr: "12000",
      estimated_daily_cost_npr: "4000", within_original_budget: false, over_budget_npr: "2000",
      cost_assumption: "Synthetic estimate", month_source: "https://example.org/season",
      matched_tags: ["nature"], contributions: [{tag: "nature", contribution: 0.8}],
    }],
  };
  const fetcher = vi.fn().mockResolvedValue({ ok: true, json: async () => data });
  vi.stubGlobal("fetch", fetcher);
  render(<Recommendations session={session}/>);
  preferences();
  const add = screen.getByRole("button", { name: "Add nature" });
  fireEvent.click(add);
  fireEvent.click(add);
  fireEvent.click(screen.getByRole("button", { name: "Find destinations" }));
  await screen.findByRole("heading", {name:"Example lake"});
  const choice = screen.getByRole("checkbox", {name: "Include Example lake in itinerary"});
  const build = screen.getByRole("button", {name: "Plan selected stops"});
  expect(build.disabled).toBe(true);
  fireEvent.click(choice);
  fireEvent.click(build);
  expect(screen.getByRole("heading", {name:"Plan your Nepal trip"})).toBeTruthy();
  fireEvent.click(screen.getByRole("button", {name:"← Back to ranked stops"}));
  expect(choice.checked).toBe(true);
  fireEvent.click(choice);
  expect(build.disabled).toBe(true);
  const [url, request] = fetcher.mock.calls[0];
  expect(url).toMatch(/\/recommendations$/);
  expect(request.headers.Authorization).toBe("Bearer test-token");
  expect(JSON.parse(request.body)).toEqual({budget_min_npr:"0",budget_max_npr:"10000",travel_month:4,trip_days:3,interests:["nature","nature"]});
  expect(screen.getByText(/NPR 2,000 above/)).toBeTruthy();
  expect(within(screen.getByRole("status")).getByText(/\+20%/)).toBeTruthy();
  fireEvent.click(screen.getByText("Why this destination?"));
  expect(screen.getByText(/NPR 12,000 for 3 days at NPR 4,000 per day\. Synthetic estimate/)).toBeTruthy();
  expect(screen.getByText(/nature \+0.800/)).toBeTruthy();
  expect(screen.getByRole("link",{name:"View seasonal source"}).href).toBe("https://example.org/season");
});

it("submits flexible dates by default and after clearing a selected month", async () => {
  const fetcher = vi.fn().mockResolvedValue({ ok: true, json: async () => ({
    travel_month: null, season: null, original_cap_npr: "10000", budget_relaxed: false,
    candidates_before_budget: 0, destinations_with_cost_and_suitable_month: null, results: [],
  }) });
  vi.stubGlobal("fetch", fetcher);
  render(<Recommendations session={session}/>);
  fireEvent.change(screen.getByLabelText("Maximum budget (NPR)"), { target: { value: "10000" } });
  const month = screen.getByRole("combobox", { name: "Travel month (optional)" });
  const submit = screen.getByRole("button", { name: "Find destinations" });
  expect(month.required).toBe(false);
  expect(month.selectedOptions[0].textContent).toBe("Any month");
  fireEvent.click(submit);
  expect(await screen.findByText(/Any month · Season unchecked/)).toBeTruthy();
  fireEvent.change(month, { target: { value: "4" } });
  fireEvent.change(month, { target: { value: "" } });
  fireEvent.click(submit);
  expect(await screen.findByText("No active destination has a cost estimate.")).toBeTruthy();
  expect(fetcher.mock.calls.map(([, init]) => JSON.parse(init.body).travel_month)).toEqual([null, null]);
});

it("shows the seeded daily range and fees without the import filename or row ID", async () => {
  const sourceNote = "TripSathi_Destinations_Cost_Seasonal.csv, row D001: estimated daily range NPR 3,400–6,100. Uses the upper estimate for budget checks. Entry and permit fees are not separately added.";
  const item = {
    destination_id: "D001", name: "Ilam Tea Gardens", estimated_daily_cost_npr: "6100",
    estimated_trip_cost_npr: "6100", cost_assumption: sourceNote, within_original_budget: true,
    score: 0, matched_tags: [], contributions: [], month_source: "Season fixture",
  };
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({
    travel_month: 4, season: "dry", original_cap_npr: "10000", results: [item],
  }) }));
  render(<Recommendations session={session}/>);
  preferences();
  fireEvent.change(screen.getByLabelText("Trip days"), { target: { value: "1" } });
  fireEvent.click(screen.getByRole("button", { name: "Find destinations" }));
  fireEvent.click(await screen.findByText("Why this destination?"));
  const cost = screen.getByText("Cost estimate").parentElement.textContent;
  expect(cost).toContain("NPR 6,100 for 1 day. Estimated daily range: NPR 3,400–6,100.");
  expect(cost).toContain("Uses the upper estimate for budget checks. Entry and permit fees are not separately added.");
  expect(cost).not.toMatch(/\.csv|D001/);
});

it("shows distinct missing-evidence and service-error states on resubmit", async () => {
  vi.stubGlobal("fetch", vi.fn()
    .mockResolvedValueOnce({ok:true,json:async()=>({travel_month:4,season:"dry",original_cap_npr:"10000",effective_cap_npr:"12000",budget_relaxed:true,candidates_before_budget:0,destinations_with_cost_and_suitable_month:0,results:[]})})
    .mockResolvedValueOnce({ok:false,json:async()=>({detail:"Catalog has changed. Try again shortly."})}));
  render(<Recommendations session={session}/>);
  preferences();
  const submit = screen.getByRole("button",{name:"Find destinations"});
  fireEvent.click(submit);
  expect(await screen.findByText(/No destination has both/)).toBeTruthy();
  fireEvent.click(submit);
  expect((await screen.findByRole("alert")).textContent).toMatch(/Catalog has changed/);
  expect(screen.queryByText(/No matching destinations/)).toBeNull();
});

it("retains guest preferences across sign-in and rejects an inverted budget", () => {
  const onSignIn=vi.fn();
  const fetcher=vi.fn();
  vi.stubGlobal("fetch",fetcher);
  const {rerender}=render(<Recommendations onSignIn={onSignIn}/>);
  preferences();
  fireEvent.click(screen.getByRole("button",{name:"Sign in to find destinations"}));
  expect(onSignIn).toHaveBeenCalledOnce();
  rerender(<Recommendations session={session}/>);
  expect(screen.getByLabelText("Maximum budget (NPR)").value).toBe("10000");
  fireEvent.change(screen.getByLabelText("Minimum budget (NPR)"), { target: {value:"11000"} });
  fireEvent.click(screen.getByRole("button",{name:"Find destinations"}));
  expect(screen.getByRole("alert").textContent).toMatch(/Minimum budget/);
  expect(fetcher).not.toHaveBeenCalled();
});
