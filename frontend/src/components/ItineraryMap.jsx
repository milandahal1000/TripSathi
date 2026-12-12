import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const latLng = ([longitude, latitude]) => [latitude, longitude];

function addPin(map, point, badge, label, kind) {
  const content = document.createElement("span");
  content.textContent = label;
  const icon = L.divIcon({
    className: "trip-pin trip-pin-" + kind,
    html: String(badge),
    iconSize: [28, 28],
  });
  L.marker(point, { icon, title: label }).bindTooltip(content).addTo(map);
}

function RoadMap({ days, origin }) {
  const container = useRef(null);
  const [tileError, setTileError] = useState(false);
  useEffect(() => {
    const map = L.map(container.current, { scrollWheelZoom: false, zoomSnap: 0.25 });
    const tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
    }).addTo(map);
    tiles.on("tileerror", () => setTileError(true));
    const start = latLng(days[0].route_line[0] ?? days[0].start);
    const bounds = L.latLngBounds([start]);
    for (const day of days) {
      if (day.route_line.length < 2) continue;
      // Separate provider lines keep missing days from becoming straight-line shortcuts.
      const points = day.route_line.map(latLng);
      const color = day.number % 2 ? "#005f49" : "#ac4800";
      L.polyline(points, { color: "white", weight: 9, interactive: false }).addTo(map);
      const line = L.polyline(points, { color, weight: 5, smoothFactor: 0.5 })
        .bindTooltip("Day " + day.number)
        .addTo(map);
      bounds.extend(line.getBounds());
    }

    // Parks and other landmarks can lie away from the road ORS reaches.
    const last = days.flatMap((day) => day.stops).at(-1);
    addPin(map, start, "S", "Start · " + origin, "start");
    let number = 0;
    for (const day of days) {
      for (const stop of day.stops) {
        const end = stop === day.stops.at(-1) && day.route_line.at(-1);
        const point = latLng(end || stop.coordinates);
        bounds.extend(point);
        number += 1;
        const label = stop === last ? "End" : "Stop " + number;
        addPin(map, point, number, label + " · " + stop.name, stop === last ? "end" : "stop");
      }
    }
    if (days.some((day) => day.route_line.length > 1 || day.distance_metres > 0 || day.travel_minutes > 0)) {
      map.attributionControl.addAttribution(
        '&copy; <a href="https://openrouteservice.org/">openrouteservice</a> by HeiGIT',
      );
    }
    const fit = () => map.fitBounds(bounds, { padding: [32, 36], maxZoom: 15, animate: false });
    map.on("resize", fit);
    fit();
    return () => map.remove();
  }, [days, origin]);

  return <>
    {tileError && <p role="status">Some map tiles could not load. Driving details are listed by day.</p>}
    <div className="itinerary-map" ref={container} aria-label="Itinerary map with driving routes and scheduled stops" />
  </>;
}

export default function ItineraryMap({ days, startName }) {
  const [number, setNumber] = useState(0);
  const travelDays = days.filter((day) => day.stops.length);
  const index = travelDays.findIndex((day) => day.number === number);
  const visible = index < 0 ? days : [travelDays[index]];
  const origin = index > 0 ? travelDays[index - 1].stops.at(-1).name : startName;
  const stops = visible.flatMap((day) => day.stops);
  const missing = visible.filter((day) => day.distance_metres > 0 && day.route_line.length < 2);
  const metres = visible.reduce((sum, day) => sum + day.distance_metres, 0);
  const minutes = visible.reduce((sum, day) => sum + day.travel_minutes, 0);

  if (!stops.length) return <p>No stops were scheduled from {origin}. Check the unscheduled stops below.</p>;

  return <>
    {travelDays.length > 1 && <label className="route-picker">
      Show route
      <select value={number} onChange={(event) => setNumber(Number(event.target.value))}>
        <option value={0}>Full trip</option>
        {travelDays.map((day) => <option key={day.number} value={day.number}>Day {day.number}</option>)}
      </select>
    </label>}
    <div aria-live="polite">
      <div className="route-order">
        <span><b className="trip-pin-start">S</b>{origin}</span>
        {stops.map((stop, i) => <span key={stop.destination_id}>
          <span aria-hidden="true">→</span>
          <b className={i === stops.length - 1 ? "trip-pin-end" : "trip-pin-stop"}>{i + 1}</b>
          {stop.name}
        </span>)}
      </div>
      {metres > 0 ? <p>Estimated drive · {(metres / 1000).toLocaleString("en-NP", { maximumFractionDigits: 2 })} km · {minutes} min</p>
        : <p>No driving needed between these stops.</p>}
      {missing.map((day) => <p key={day.number}>Day {day.number} has driving estimates only. Its road line is unavailable.</p>)}
    </div>
    {visible.some((day) => day.route_line.length > 1) &&
      <small>Routes end at nearby roads. Allow extra time to reach sites away from the road.</small>}
    <RoadMap days={visible} origin={origin} key={number} />
  </>;
}
