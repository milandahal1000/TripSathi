import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import L from "leaflet";

import ItineraryMap from "./ItineraryMap.jsx";

vi.mock("leaflet", () => {
  const layer = () => ({
    on: vi.fn(),
    bindTooltip() { return this; },
    addTo() { return this; },
    getBounds: vi.fn(),
  });
  return { default: {
    map: () => ({ ...layer(), fitBounds: vi.fn(), remove: vi.fn(),
      attributionControl: { addAttribution: vi.fn() } }),
    tileLayer: layer,
    marker: vi.fn(layer),
    polyline: vi.fn(layer),
    latLngBounds: () => ({ extend: vi.fn() }),
    divIcon: vi.fn(),
  } };
});

const days = [
  { number: 1, start: [85, 27], travel_minutes: 15, distance_metres: 5200,
    stops: [{ destination_id: "a", name: "First", coordinates: [85.1, 27.2] }],
    route_line: [[85, 27], [85.05, 27.1], [85.11, 27.2]] },
  { number: 2, start: [85.1, 27.2], travel_minutes: 20, distance_metres: 6800,
    stops: [{ destination_id: "b", name: "Last", coordinates: [85.2, 27.5] }],
    route_line: [[85.11, 27.2], [85.15, 27.4], [85.2, 27.5]] },
];

beforeEach(() => vi.clearAllMocks());

it("follows the supplied roads, then focuses the chosen day from its overnight start", () => {
  render(<ItineraryMap days={days} startName="Base" />);
  expect(screen.getByText(/12 km · 35 min/)).toBeTruthy();
  expect(L.polyline.mock.calls[0][0]).toEqual([[27, 85], [27.1, 85.05], [27.2, 85.11]]);
  expect(L.marker.mock.calls[1][0]).toEqual([27.2, 85.11]);
  L.polyline.mockClear();
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "2" } });
  expect(screen.getByText(/6.8 km · 20 min/)).toBeTruthy();
  expect(screen.queryByText(/Base/)).toBeNull();
  expect(L.polyline.mock.calls.every(([points]) => points[0][0] === 27.2)).toBe(true);
  expect(L.marker.mock.calls.at(-2)[1].title).toBe("Start · First");
});

it("never joins missing road segments with straight lines", () => {
  render(<ItineraryMap days={[{ ...days[0], route_line: [] }]} startName="Base" />);
  expect(screen.getByText(/road line is unavailable/)).toBeTruthy();
  expect(L.polyline).not.toHaveBeenCalled();
});

it("explains an empty plan without presenting a lone start marker as a route", () => {
  render(<ItineraryMap days={[{ ...days[0], stops: [], route_line: [] }]} startName="Base" />);
  expect(screen.getByText(/No stops were scheduled from Base/)).toBeTruthy();
  expect(L.marker).not.toHaveBeenCalled();
});
