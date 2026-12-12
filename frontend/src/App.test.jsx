import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("./components/GoogleSignIn.jsx", () => ({
  default: ({ onCredential }) => (
    <button onClick={() => onCredential("mock-google-id-token")}>Mock Google sign-in</button>
  ),
}));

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

const emptyPage = {
  items: [],
  total: 0,
  page: 1,
  page_size: 12,
  total_pages: 0,
};

function jsonResponse(payload, ok = true) {
  return Promise.resolve({ ok, json: () => Promise.resolve(payload) });
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  window.location.hash = "";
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
      screen.getByRole("heading", { name: "Find your way across all seven provinces of Nepal." }),
    ).toBeTruthy();
    expect(await screen.findByRole("heading", { name: "Ilam Tea Gardens" })).toBeTruthy();
    expect(screen.getByText("Approximate")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toContain("1 destination");

    const requestUrl = new URL(fetchMock.mock.calls[0][0]);
    expect(requestUrl.pathname).toBe("/api/v1/destinations");
    expect(requestUrl.searchParams.get("page_size")).toBe("12");
  });

  it("sends hero search text to the destination catalog", async () => {
    const fetchMock = vi.fn(() => jsonResponse(page));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await screen.findByRole("heading", { name: "Ilam Tea Gardens" });
    fireEvent.change(screen.getByRole("searchbox", { name: "Search Nepal destinations" }), {
      target: { value: "Pokhara" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Search" }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(new URL(fetchMock.mock.calls[1][0]).searchParams.get("q")).toBe("Pokhara");
    expect(screen.getByPlaceholderText("Name, district or province").value).toBe("Pokhara");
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
    fireEvent.click(screen.getByRole("button", { name: /apply filters/i }));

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

  it("registers, signs in, and signs out through the account API", async () => {
    const fetchMock = vi.fn((url) => {
      const path = new URL(url).pathname;
      if (path === "/api/v1/destinations") return jsonResponse(emptyPage);
      if (path.endsWith("/auth/login")) {
        return jsonResponse({ access_token: "temporary-token", token_type: "bearer" });
      }
      if (path.endsWith("/auth/me")) {
        return jsonResponse({
          id: 7,
          display_name: "Milan",
          email: "milan@example.com",
          role: "user",
        });
      }
      return jsonResponse({});
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    const dialog = screen.getByRole("dialog");
    fireEvent.change(within(dialog).getByLabelText("Email or phone number"), {
      target: { value: "milan@example.com" },
    });
    fireEvent.change(within(dialog).getByLabelText("Password"), {
      target: { value: "secure-password" },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Hi, Milan")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(await screen.findByText("You are signed out.")).toBeTruthy();
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith("/auth/logout"))).toBe(
      true,
    );
    expect(window.localStorage.length).toBe(0);
  });

  it("creates an account and returns to sign-in only after API success", async () => {
    const fetchMock = vi.fn((url) => {
      const path = new URL(url).pathname;
      return path.endsWith("/destinations")
        ? jsonResponse(emptyPage)
        : jsonResponse({ id: 8, display_name: "Milan", email: "milan@example.com" });
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    const dialog = screen.getByRole("dialog");
    fireEvent.click(within(dialog).getByRole("button", { name: "Create an account" }));
    fireEvent.change(within(dialog).getByLabelText("Name"), {
      target: { value: "Milan" },
    });
    fireEvent.change(within(dialog).getByLabelText("Email address"), {
      target: { value: "milan@example.com" },
    });
    const password = within(dialog).getByLabelText("Password");
    expect(document.getElementById(password.getAttribute("aria-describedby")).textContent)
      .toContain("8–128 characters with at least one uppercase letter, one number, and one special character");
    for (const value of ["Trai#42", "trail#42", "Trail#xx", "Trails42", "Trail 42", "A1!" + "x".repeat(126)]) {
      fireEvent.change(password, { target: { value } });
      expect(password.checkValidity()).toBe(false);
    }
    fireEvent.click(within(dialog).getByRole("button", { name: "Create account" }));
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith("/auth/register"))).toBe(false);
    fireEvent.change(password, { target: { value: "Trail#42" } });
    expect(password.checkValidity()).toBe(true);
    fireEvent.click(within(dialog).getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Account created. Sign in with your new details.")).toBeTruthy();
    const registerCall = fetchMock.mock.calls.find(([url]) =>
      String(url).endsWith("/auth/register"),
    );
    expect(registerCall[1].method).toBe("POST");
    expect(JSON.parse(registerCall[1].body)).toEqual({
      display_name: "Milan",
      email: "milan@example.com",
      password: "Trail#42",
    });
    expect(within(dialog).getByLabelText("Email or phone number")).toBeTruthy();
  });

  it("registers with phone only and carries it into phone sign-in", async () => {
    const fetchMock = vi.fn((url) => {
      const path = new URL(url).pathname;
      if (path === "/api/v1/destinations") return jsonResponse(emptyPage);
      if (path.endsWith("/auth/register")) return jsonResponse({ id: 9 });
      if (path.endsWith("/auth/login")) return jsonResponse({ access_token: "phone-token" });
      if (path.endsWith("/auth/me")) {
        return jsonResponse({ id: 9, display_name: "Milan", phone_number: "+9779812345678", role: "user" });
      }
      return jsonResponse({});
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    const dialog = screen.getByRole("dialog");
    fireEvent.click(within(dialog).getByRole("button", { name: "Create an account" }));
    fireEvent.change(within(dialog).getByLabelText("Name"), { target: { value: "Milan" } });
    fireEvent.change(within(dialog).getByPlaceholderText("+977…"), { target: { value: "+9779812345678" } });
    fireEvent.change(within(dialog).getByLabelText("Password"), { target: { value: "Trail#42" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Account created. Sign in with your new details.")).toBeTruthy();
    const registerCall = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/auth/register"));
    expect(JSON.parse(registerCall[1].body)).toEqual({
      display_name: "Milan", phone_number: "+9779812345678", password: "Trail#42",
    });
    expect(within(dialog).getByLabelText("Email or phone number").value).toBe("+9779812345678");
    fireEvent.change(within(dialog).getByLabelText("Password"), { target: { value: "Trail#42" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Hi, Milan")).toBeTruthy();
    const loginCall = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/auth/login"));
    expect(JSON.parse(loginCall[1].body)).toEqual({ identifier: "+9779812345678", password: "Trail#42" });
  });

  it("signs in with the Google credential returned by the identity button", async () => {
    vi.stubEnv("VITE_GOOGLE_CLIENT_ID", "test-web-client");
    const fetchMock = vi.fn((url) => {
      const path = new URL(url).pathname;
      if (path.endsWith("/destinations")) return jsonResponse(emptyPage);
      if (path.endsWith("/auth/google")) return jsonResponse({ access_token: "google-token" });
      if (path.endsWith("/auth/me")) return jsonResponse({ id: 10, display_name: "Milan", role: "user" });
      return jsonResponse({});
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Mock Google sign-in" }));
    expect(await screen.findByText("Hi, Milan")).toBeTruthy();
    const googleCall = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/auth/google"));
    expect(JSON.parse(googleCall[1].body)).toEqual({ credential: "mock-google-id-token" });
  });

  it("lets an administrator create catalog entries in the admin screen", async () => {
    let catalogItem = null;
    const fetchMock = vi.fn((url, options = {}) => {
      const path = new URL(url).pathname;
      if (path === "/api/v1/destinations") return jsonResponse(emptyPage);
      if (path.endsWith("/auth/login")) return jsonResponse({ access_token: "admin-token" });
      if (path.endsWith("/auth/me")) return jsonResponse({ id: 1, display_name: "Admin", role: "admin" });
      if (path.endsWith("/admin/dashboard")) return jsonResponse({
        registered_users: 10, total_destinations: 1, active_destinations: 1, saved_trips: 0,
        rating_count: 1, average_rating: 0, provinces: [{ name: "Gandaki", count: 1 }], most_saved: [],
      });
      if (path.endsWith("/admin/destinations") && options.method === "POST") {
        catalogItem = { id: "D900", name_en: "Test Lake", province: "Gandaki", is_active: true };
        return jsonResponse(catalogItem);
      }
      if (path.endsWith("/admin/destinations/D900") && options.method === "PATCH") {
        catalogItem = { ...catalogItem, ...JSON.parse(options.body) };
        return jsonResponse(catalogItem);
      }
      if (path.endsWith("/admin/destinations/D900") && options.method === "DELETE") {
        catalogItem = { ...catalogItem, is_active: false };
        return { status: 204, ok: true };
      }
      if (path.endsWith("/admin/destinations")) {
        return jsonResponse({ items: catalogItem ? [catalogItem] : [], total: catalogItem ? 1 : 0, total_pages: catalogItem ? 1 : 0 });
      }
      return jsonResponse({});
    });
    vi.stubGlobal("fetch", fetchMock);
    window.location.hash = "#admin";
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    const dialog = screen.getByRole("dialog");
    fireEvent.change(within(dialog).getByLabelText("Email or phone number"), { target: { value: "admin@example.com" } });
    fireEvent.change(within(dialog).getByLabelText("Password"), { target: { value: "secure-password" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("heading", { name: "Manage destinations" })).toBeTruthy();
    expect(await screen.findByText("0.0 / 5")).toBeTruthy();
    expect(screen.getByText("1 in-app rating")).toBeTruthy();
    const search = screen.getByRole("searchbox");
    fireEvent.change(search, { target: { value: "Lake & Hill" } });
    fireEvent.click(screen.getByRole("button", { name: "Search" }));
    await screen.findByText("No matching destinations.");
    expect(fetchMock.mock.calls.some(([url]) => new URL(url).searchParams.get("q") === "Lake & Hill")).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Clear" }));
    fireEvent.click(screen.getByRole("button", { name: "Add destination" }));
    const form = screen.getByRole("heading", { name: "Add destination" }).closest("form");
    fireEvent.change(within(form).getByLabelText("Destination ID"), { target: { value: "D900" } });
    fireEvent.change(within(form).getByLabelText("English name"), { target: { value: "Test Lake" } });
    fireEvent.click(within(form).getByRole("button", { name: "Save destination" }));

    expect(await screen.findByText("Saved Test Lake (D900).")).toBeTruthy();
    const createCall = fetchMock.mock.calls.find(([url, options]) =>
      new URL(url).pathname === "/api/v1/admin/destinations" && options.method === "POST",
    );
    expect(new URL(createCall[0]).pathname).toBe("/api/v1/admin/destinations");
    expect(createCall[1].headers.Authorization).toBe("Bearer admin-token");
    expect(JSON.parse(createCall[1].body)).toMatchObject({ id: "D900", name_en: "Test Lake" });

    fireEvent.click(await screen.findByRole("button", { name: "Edit Test Lake" }));
    const editForm = screen.getByRole("heading", { name: "Edit D900" }).closest("form");
    fireEvent.change(within(editForm).getByLabelText("English name"), { target: { value: "Renamed Lake" } });
    fireEvent.click(within(editForm).getByRole("button", { name: "Save destination" }));
    expect(await screen.findByText("Saved Renamed Lake (D900).")).toBeTruthy();

    fireEvent.click(await screen.findByRole("button", { name: "Deactivate Renamed Lake" }));
    fireEvent.click(screen.getByRole("button", { name: "Confirm deactivation" }));
    expect(await screen.findByText("Deactivated Renamed Lake. It is now hidden from travelers.")).toBeTruthy();
    expect(fetchMock.mock.calls.some(([url, options]) =>
      new URL(url).pathname === "/api/v1/admin/destinations/D900" && options.method === "PATCH",
    )).toBe(true);
    expect(fetchMock.mock.calls.some(([url, options]) =>
      new URL(url).pathname === "/api/v1/admin/destinations/D900" && options.method === "DELETE",
    )).toBe(true);
  });

  it("keeps the admin screen unavailable to a traveler session", async () => {
    const fetchMock = vi.fn((url) => {
      const path = new URL(url).pathname;
      if (path === "/api/v1/destinations") return jsonResponse(emptyPage);
      if (path.endsWith("/auth/login")) return jsonResponse({ access_token: "traveler-token" });
      if (path.endsWith("/auth/me")) return jsonResponse({ id: 2, display_name: "Traveler", role: "user" });
      return jsonResponse({});
    });
    vi.stubGlobal("fetch", fetchMock);
    window.location.hash = "#admin";
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    const dialog = screen.getByRole("dialog");
    fireEvent.change(within(dialog).getByLabelText("Email or phone number"), { target: { value: "user@example.com" } });
    fireEvent.change(within(dialog).getByLabelText("Password"), { target: { value: "secure-password" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Hi, Traveler")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Manage destinations" })).toBeNull();
    expect(fetchMock.mock.calls.some(([url]) => String(url).includes("/admin/"))).toBe(false);
  });

  it("shows server validation errors without claiming sign-in succeeded", async () => {
    const fetchMock = vi.fn((url) => {
      const path = new URL(url).pathname;
      if (path.endsWith("/destinations")) return jsonResponse(emptyPage);
      return jsonResponse({ detail: "Incorrect email or password." }, false);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    const dialog = screen.getByRole("dialog");
    fireEvent.change(within(dialog).getByLabelText("Email or phone number"), {
      target: { value: "milan@example.com" },
    });
    fireEvent.change(within(dialog).getByLabelText("Password"), {
      target: { value: "wrong-password" },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sign in" }));

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Incorrect email or password.");
    expect(screen.queryByText("Hi, Milan")).toBeNull();
  });

  it("closes the account dialog with Escape and returns focus to its trigger", async () => {
    vi.stubGlobal("fetch", vi.fn(() => jsonResponse(emptyPage)));
    render(<App />);
    const trigger = screen.getByRole("button", { name: "Sign in" });
    trigger.focus();
    fireEvent.click(trigger);
    const dialog = screen.getByRole("dialog");

    expect(document.activeElement).toBe(within(dialog).getByLabelText("Email or phone number"));
    fireEvent.keyDown(dialog, { key: "Escape" });

    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(trigger);
  });
});
