import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "./App.jsx";

describe("TripSathi landing shell", () => {
  it("introduces the app and states that the catalog is not connected yet", () => {
    render(<App />);

    expect(
      within(screen.getByRole("banner")).getByRole("link", {
        name: "TripSathi home",
      }),
    ).toBeTruthy();
    expect(
      screen.getByRole("heading", { name: "Find your kind of journey." }),
    ).toBeTruthy();
    expect(screen.getByRole("status").textContent).toContain(
      "destination catalogue is being prepared",
    );
  });

  it("provides in-page navigation to the planning and discovery sections", () => {
    render(<App />);

    expect(screen.getByRole("link", { name: /start planning/i }).getAttribute("href")).toBe(
      "#plan",
    );
    expect(screen.getByRole("link", { name: /destinations/i }).getAttribute("href")).toBe(
      "#destinations",
    );
  });
});
