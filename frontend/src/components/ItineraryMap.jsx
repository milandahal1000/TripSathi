import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const latLng = ([longitude, latitude]) => [latitude, longitude];

export default function ItineraryMap({ days }) {
  const container = useRef(null);
  const [tileError, setTileError] = useState(false);
  useEffect(() => {
    const map = L.map(container.current, { scrollWheelZoom: false });
    const tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
    }).addTo(map);
    tiles.on("tileerror", () => setTileError(true));
    const positions = [];
    const marker = (coordinates, label, color) => {
      const point = latLng(coordinates);
      positions.push(point);
      const text = document.createElement("span");
      text.textContent = label;
      L.circleMarker(point, { radius: 7, color, fillOpacity: 0.9 }).bindTooltip(text).addTo(map);
    };
    marker(days[0].start, "Starting location", "#a96120");
    for (const day of days) {
      if (day.route_line.length > 1) {
        const points = day.route_line.map(latLng);
        L.polyline(points, { color: day.number % 2 ? "#155943" : "#975c27", weight: 4 }).addTo(map);
        for (const point of points) positions.push(point);
      }
      for (const stop of day.stops)
        marker(stop.coordinates, `Day ${day.number} · ${stop.name}`, "#155943");
    }
    if (days.some((day) => day.route_line.length > 1 || day.distance_metres > 0 || day.travel_minutes > 0)) {
      map.attributionControl.addAttribution(
        '&copy; <a href="https://openrouteservice.org/">openrouteservice</a> by HeiGIT',
      );
    }
    map.fitBounds(L.latLngBounds(positions), { padding: [22, 22], maxZoom: 13 });
    return () => map.remove();
  }, [days]);
  return (
    <>
      {tileError && (
        <p role="status">
          Some map tiles could not load. Stop and driving details are listed by day.
        </p>
      )}
      <div
        className="itinerary-map"
        ref={container}
        aria-label="Itinerary map with starting point and scheduled stops"
      />
    </>
  );
}
