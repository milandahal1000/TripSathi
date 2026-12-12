import { useEffect, useRef, useState } from "react";
import { findStartingPlaces, generateItinerary } from "../services/destinations.js";

import PreferenceFields from "../components/PreferenceFields.jsx";
import { months, readPreferences } from "../services/preferences.js";
import ItineraryView from "../components/ItineraryView.jsx";
import SaveTripForm from "../components/SaveTripForm.jsx";

const npr = (value) => `NPR ${Number(value).toLocaleString("en-NP")}`;

export default function ItineraryBuilder({ selected, profile, defaults, initialPlace, token, onBack }) {
  const placeInput = useRef(null);
  const [base, setBase] = useState(initialPlace?.name ?? "");
  const [place, setPlace] = useState(initialPlace ?? null);
  const [lookup, setLookup] = useState(null);
  const query = base.trim();
  const matches = lookup?.query === query ? lookup.matches : null;
  useEffect(() => {
    if (place || query.length < 2) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const found = await findStartingPlaces(token, query, controller.signal);
        if (!controller.signal.aborted) setLookup({ query, matches: found });
      } catch {
        if (!controller.signal.aborted) setLookup({ query, failed: true });
      }
    }, 200);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [place, query, token]);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const request = useRef(null);
  const heading = useRef(null);
  useEffect(() => {
    heading.current?.focus();
    return () => request.current?.abort();
  }, []);

  async function submit(event) {
    event.preventDefault();
    if (busy) return;
    const values = new FormData(event.currentTarget);
    const preferences = profile ?? readPreferences(event.currentTarget);
    if (Number(preferences.budget_min_npr) > Number(preferences.budget_max_npr)) {
      setError("Minimum budget must be at or below the maximum budget.");
      return;
    }
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setResult(null);
    setError("");
    try {
      let start = place;
      if (!start) {
        if (query.length < 2)
          throw new Error("Enter at least two letters for your starting point.");
        const found = matches ?? (await findStartingPlaces(token, query, controller.signal));
        if (controller.signal.aborted) return;
        setLookup({ query, matches: found });
        const exact = found.filter((item) => item.exact_match);
        if (exact.length !== 1) {
          throw new Error(
            found.length
              ? "Choose a matching starting point below the place name."
              : "No matching starting point. Try a nearby town or destination.",
          );
        }
        start = exact[0];
        setPlace(start);
        setBase(start.name);
      }
      const trip = {
        origin: start.coordinates,
        profile: {
          ...preferences,
          travel_month: Number(values.get("month") || preferences.travel_month),
        },
        daily_limit_minutes: Math.round(Number(values.get("hours")) * 60),
        daily_allowance_npr: values.get("allowance"),
        visits: selected.map((item) => ({
          destination_id: item.destination_id,
          visit_minutes: values.get("visit-" + item.destination_id)
            ? Number(values.get("visit-" + item.destination_id))
            : null,
        })),
      };
      const plan = await generateItinerary(token, trip, controller.signal);
      if (!controller.signal.aborted)
        setResult({
          plan,
          trip,
          startName:
            start.area && start.name !== start.area ? `${start.name}, ${start.area}` : start.name,
        });
    } catch (cause) {
      if (!controller.signal.aborted)
        setError(cause.message || "Could not generate this itinerary.");
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  return (
    <section className="trip-builder">
      <button type="button" className="trip-back" onClick={onBack}>
        ← Back to {profile ? "ranked stops" : "destinations"}
      </button>
      <div className="match-heading">
        <h1 tabIndex={-1} ref={heading}>
          Plan your Nepal trip
        </h1>
        <p>
          {profile && <>{profile.trip_days} {profile.trip_days === 1 ? "day" : "days"} · Original budget{" "}
            {npr(profile.budget_max_npr)} · </>}
          {selected.length} {selected.length === 1 ? "stop" : "stops"} selected
        </p>
      </div>
      <form
        className="catalog-filters trip-form"
        onSubmit={submit}
        onChange={() => {
          setResult(null);
          setError("");
        }}
      >
        {!profile && <fieldset className="explore-preferences" disabled={busy}>
          <legend>Trip preferences</legend>
          <PreferenceFields defaults={defaults} stops={selected} />
          <p>Visits outside the months below stay unscheduled. The planner also checks your budget, available time and driving routes.</p>
          <ul>
            {selected.map((item) => <li key={item.destination_id}>
              <strong>{item.name}</strong> · {item.planning_months.map((m) => months[m - 1].slice(0, 3)).join(", ")}
            </li>)}
          </ul>
        </fieldset>}
        <fieldset disabled={busy}>
          <legend>Trip settings</legend>
          <div className="preference-fields">
            <div className="starting-place">
              <label>
                Starting point
                <input
                  ref={placeInput}
                  type="text"
                  required
                  minLength={2}
                  maxLength={120}
                  autoComplete="off"
                  value={base}
                  placeholder="e.g. Kathmandu"
                  aria-describedby="starting-place-hint"
                  onChange={(event) => {
                    setBase(event.target.value);
                    setPlace(null);
                  }}
                />
              </label>
              <small id="starting-place-hint">
                Add a district after a comma to narrow the search.
              </small>
              {place && <small>{place.area}</small>}
              {!place && matches?.length > 0 && (
                <ul aria-label="Matching starting points">
                  {matches.map((item) => (
                    <li key={item.id}>
                      <button
                        type="button"
                        onClick={() => {
                          setPlace(item);
                          setBase(item.name);
                          setError("");
                          setResult(null);
                          placeInput.current?.focus();
                        }}
                      >
                        <strong>{item.name}</strong>{" "}
                        <small>
                          {item.area} ·{" "}
                          {item.id.startsWith("geonames-") ? "Settlement" : "Destination"}
                        </small>
                      </button>
                      {matches.some(
                        (other) =>
                          other.id !== item.id &&
                          other.name === item.name &&
                          other.area === item.area,
                      ) && (
                        <a
                          href={`https://www.openstreetmap.org/?mlat=${item.coordinates[1]}&mlon=${item.coordinates[0]}#map=15/${item.coordinates[1]}/${item.coordinates[0]}`}
                          target="_blank"
                          rel="noreferrer"
                        >
                          View on map
                        </a>
                      )}
                    </li>
                  ))}
                </ul>
              )}
              {!place && matches?.length === 0 && (
                <small role="status">No matches. Try a nearby town or destination.</small>
              )}
              {!place && lookup?.query === query && lookup.failed && (
                <small role="status">
                  Place search is unavailable. Generate your itinerary to retry.
                </small>
              )}
            </div>
            {profile && !profile.travel_month && (
              <label>
                Travel month for itinerary
                <select name="month" required defaultValue="">
                  <option value="">Choose a month</option>
                  {Array.from({ length: 12 }, (_, i) => (
                    <option key={i} value={i + 1}>
                      {new Date(2000, i, 1).toLocaleString("en", { month: "long" })}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Hours per day
              <input
                name="hours"
                type="number"
                required
                min="0.25"
                max="24"
                step="0.25"
                defaultValue="8"
              />
            </label>
            <label>
              Daily allowance (NPR)
              <input name="allowance" type="number" required min="0" step=".01" />
            </label>
          </div>
          <p>
            Your allowance covers food, lodging, transport and fees every day. Each day starts where
            the previous day ended.
          </p>
          <small>
            Settlement data from <a href="https://www.geonames.org/">GeoNames</a>.
          </small>
        </fieldset>
        <fieldset disabled={busy}>
          <legend>Time at each stop</legend>
          <p>
            Enter the minutes you want to spend at each stop. A blank field uses the catalog
            estimate. If neither is available, the stop stays unscheduled.
          </p>
          <div className="preference-fields">
            {selected.map((item) => (
              <label key={item.destination_id}>
                {item.name}
                <input
                  name={"visit-" + item.destination_id}
                  type="number"
                  step="1"
                  min="1"
                  max="1440"
                  placeholder="Visit minutes"
                />
              </label>
            ))}
          </div>
        </fieldset>
        <button className="primary-action" type="submit" disabled={busy}>
          {busy ? "Generating itinerary…" : "Generate itinerary"}
        </button>
      </form>
      {error && (
        <p role="alert" className="auth-error">
          {error}
        </p>
      )}
      {result && (
        <>
          <ItineraryView plan={result.plan} startName={result.startName} />
          {result.plan.status !== "infeasible" && <SaveTripForm token={token} result={result} />}
        </>
      )}
    </section>
  );
}
