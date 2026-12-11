import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import SaveTripForm from "../components/SaveTripForm.jsx";
import RecommendationRating from "../components/RecommendationRating.jsx";
import SavedTrips from "./SavedTrips.jsx";

afterEach(() => vi.unstubAllGlobals());
const reply = (data, ok = true) => ({ ok, json: async () => data });

it("keeps zero distinct from unrated and preserves it when a rating update fails", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(reply({ stars: 0 }))
    .mockResolvedValueOnce(reply({ detail: "Try again." }, false));
  vi.stubGlobal("fetch", fetcher);
  render(<RecommendationRating token="token" item={{ destination_id: "D048", name: "Rara" }} />);
  expect(screen.getByText("Unrated")).toBeTruthy();
  fireEvent.click(screen.getByRole("radio", { name: "0 stars for Rara" }));
  expect(await screen.findByText("Your rating: 0 / 5")).toBeTruthy();
  expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({ destination_id: "D048", stars: 0 });
  fireEvent.click(screen.getByRole("radio", { name: "5 stars for Rara" }));
  expect((await screen.findByRole("alert")).textContent).toBe("Try again.");
  expect(screen.getByRole("radio", { name: "0 stars for Rara" }).checked).toBe(true);
});

it("retries a save with the same key and links to the confirmed server trip", async () => {
  const fetcher = vi
    .fn()
    .mockRejectedValueOnce(new Error("Connection lost"))
    .mockResolvedValueOnce(reply({ id: 12 }));
  vi.stubGlobal("fetch", fetcher);
  const result = {
    startName: "Rara",
    trip: { visits: [{ destination_id: "D048" }] },
    plan: { preview_hash: "fixture", days: [{ stops: [{ name: "Rara" }] }] },
  };
  render(<SaveTripForm token="token" result={result} />);
  fireEvent.click(screen.getByRole("button", { name: "Save trip" }));
  expect((await screen.findByRole("alert")).textContent).toBe("Connection lost");
  fireEvent.click(screen.getByRole("button", { name: "Save trip" }));
  expect((await screen.findByRole("link", { name: "Open saved trip" })).hash).toBe("#my-trips/12");
  const [first, second] = fetcher.mock.calls.map(([, opts]) => JSON.parse(opts.body));
  expect(second).toEqual(first);
  expect(first.save_key).toBeTruthy();
});

it("prompts guests to sign in and loads the signed-in traveler's summaries", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValue(
      reply({
        items: [
          {
            id: 3,
            title: "April journey",
            trip_days: 2,
            travel_month: 4,
            estimated_total_cost_npr: "5000",
          },
        ],
        has_more: false,
      }),
    );
  vi.stubGlobal("fetch", fetcher);
  const signIn = vi.fn();
  const view = render(<SavedTrips onSignIn={signIn} />);
  fireEvent.click(screen.getByRole("button", { name: "Sign in to view your trips" }));
  expect(signIn).toHaveBeenCalledOnce();
  expect(fetcher).not.toHaveBeenCalled();
  view.rerender(<SavedTrips session={{ token: "owner" }} />);
  expect(await screen.findByRole("heading", { name: "April journey" })).toBeTruthy();
  expect(fetcher.mock.calls[0][1].headers.Authorization).toBe("Bearer owner");
  expect(screen.getByRole("link", { name: "View itinerary" }).hash).toBe("#my-trips/3");
});
