import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "./App.jsx";

const destination = {
  id: "D001",
  name_en: "Ilam Tea Gardens",
  name_ne: "इलाम चियाबगान",
  description: null,
  region: null,
  district: "Ilam",
  province: "Koshi",
  latitude: 26.909,
  longitude: 87.928,
  altitude_m: 1200,
  location: null,
  category: null,
  tags: ["cultural", "hidden gem"],
  difficulty: "Easy",
  estimated_daily_cost_npr: null,
  visit_duration_minutes: null,
  typical_stay_days: 2,
  daily_budget_tier: "Low",
  nearest_transport_hub: "Bhadrapur Airport (Jhapa)",
  travel_from_kathmandu: "Flight + drive",
  source_reference: "Wikipedia: Ilam, Nepal (not yet checked)",
  source_url: null,
  source_retrieved_at: null,
  source_license: null,
  cost_assumption: null,
  data_status: "approximate",
  verified_fields: [],
  notes: "Best months supplied by CSV (unverified): Mar-May;Oct-Nov",
  updated_at: "2026-12-09T00:00:00Z",
};

const page = {
  items: [destination],
  total: 1,
  page: 1,
  page_size: 12,
  total_pages: 1,
};

function jsonResponse(payload, ok = true) {
  return Promise.resolve({ ok, json: () => Promise.resolve(payload) });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("TripSathi destination discovery", () => {
  it("keeps the landing shell and loads catalog results from the API", async () => {
    const fetchMock = vi.fn(() => jsonResponse(page));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    expect(
      within(screen.getByRole("banner")).getByRole("link", {
        name: "TripSathi home",
      }),
    ).toBeTruthy();
    expect(
      screen.getByRole("heading", { name: "Find your kind of journey." }),
    ).toBeTruthy();
    expect(await screen.findByRole("heading", { name: "Ilam Tea Gardens" })).toBeTruthy();
    expect(screen.getByText("Approximate")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toContain("1 destination");

    const requestUrl = new URL(fetchMock.mock.calls[0][0]);
    expect(requestUrl.pathname).toBe("/api/v1/destinations");
    expect(requestUrl.searchParams.get("page_size")).toBe("12");
  });

  it("submits search filters and shows an honest empty state", async () => {
    const fetchMock = vi.fn(() =>
      jsonResponse({ items: [], total: 0, page: 1, page_size: 12, total_pages: 0 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await screen.findByText(/no destinations match these filters/i);
    fireEvent.change(screen.getByLabelText("Province"), {
      target: { value: "Koshi" },
    });
    fireEvent.change(screen.getByLabelText("Interest tag"), {
      target: { value: "nature" },
    });
    fireEvent.click(screen.getByRole("button", { name: /search catalog/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    const requestUrl = new URL(fetchMock.mock.calls[1][0]);
    expect(requestUrl.searchParams.get("province")).toBe("Koshi");
    expect(requestUrl.searchParams.get("tag")).toBe("nature");
    expect(screen.getByRole("status").textContent).toContain(
      "No destinations match these filters",
    );
  });

  it("loads a destination detail with provenance and unknown-value labels", async () => {
    const fetchMock = vi.fn((url) =>
      String(url).endsWith("/D001") ? jsonResponse(destination) : jsonResponse(page),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(
      await screen.findByRole("button", { name: "View details for Ilam Tea Gardens" }),
    );

    expect(await screen.findByText("Daily cost estimate")).toBeTruthy();
    expect(screen.getByText("Source and notes")).toBeTruthy();
    expect(screen.getByText(destination.source_reference)).toBeTruthy();
    expect(screen.getByText(destination.notes)).toBeTruthy();
    expect(screen.getAllByText("Unavailable")).toHaveLength(2);
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith("/D001"))).toBe(true);
  });

  it("shows a controlled API error instead of invented catalog data", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new Error("Network unavailable"))));
    render(<App />);

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Could not load destinations");
  });
});
