import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { findStartingPlaces, generateItinerary } from "../services/destinations.js";

const ItineraryMap = lazy(() => import("../components/ItineraryMap.jsx"));
const npr = (value) => `NPR ${Number(value).toLocaleString("en-NP")}`;
const km = (metres) =>
  `${(metres / 1000).toLocaleString("en-NP", { maximumFractionDigits: 2 })} km`;

function ItineraryView({ plan, startName }) {
  const heading = useRef(null);
  useEffect(() => {
    heading.current?.focus();
  }, [plan]);
  let start = startName;
  return (
    <section className="generated-trip" aria-label="Generated itinerary">
      <div className="match-heading">
        <h2 tabIndex={-1} ref={heading}>
          Your itinerary
        </h2>
        <p>
          {
            {
              complete: "All selected stops fit.",
              partial: "Some selected stops fit.",
              infeasible: "No selected stop fits this plan.",
            }[plan.status]
          }
        </p>
      </div>
      <div className="trip-columns">
        <div className="trip-days">
          {plan.days.map((day) => {
            const origin = start;
            if (day.stops.length) start = day.stops.at(-1).name;
            return (
              <article className="trip-panel" key={day.number}>
                <h3>Day {day.number}</h3>
                <p>Start at {origin}</p>
                {day.stops.length ? (
                  <ol>
                    {day.stops.map((stop) => (
                      <li key={stop.destination_id}>
                        <strong>{stop.name}</strong>
                        <p>
                          {stop.travel_minutes} min driving · {km(stop.distance_metres)} ·{" "}
                          {stop.visit_minutes} min visiting (
                          {stop.duration_source === "traveler"
                            ? "your estimate"
                            : "catalog estimate"}
                          )
                        </p>
                      </li>
                    ))}
                  </ol>
                ) : (
                  <p>No stops scheduled.</p>
                )}
                <p>
                  {day.travel_minutes + day.visit_minutes} / {plan.daily_limit_minutes} min used ·{" "}
                  {npr(day.estimated_cost_npr)} allowance
                </p>
              </article>
            );
          })}
        </div>
        <aside className="trip-side">
          <section className="trip-panel">
            <h3>Estimated expenses</h3>
            <p>
              <strong>{npr(plan.estimated_total_npr)}</strong> for {plan.days.length}{" "}
              {plan.days.length === 1 ? "day" : "days"} · Original budget{" "}
              {npr(plan.original_budget_npr)}
            </p>
            {Number(plan.estimated_total_npr) > Number(plan.original_budget_npr) && (
              <p className="trip-over-budget">
                Allowance exceeds the budget by{" "}
                {npr(Number(plan.estimated_total_npr) - Number(plan.original_budget_npr))}.
              </p>
            )}
            <p>
              {npr(plan.days[0].estimated_cost_npr)} per day. {plan.expense_assumption}
            </p>
            <p>
              {plan.total_travel_minutes} min driving · {km(plan.total_distance_metres)} ·{" "}
              {plan.total_visit_minutes} min visiting
            </p>
          </section>
          {plan.unassigned.length > 0 && (
            <section className="trip-panel">
              <h3>Unscheduled stops</h3>
              <ul>
                {plan.unassigned.map((item) => (
                  <li key={item.destination_id}>
                    <strong>{item.name || item.destination_id}</strong> · {item.reason}
                  </li>
                ))}
              </ul>
            </section>
          )}
          <section className="trip-panel">
            <h3>Route map</h3>
            {plan.routing_messages.map((message) => (
              <p role="status" key={message}>
                {message}
              </p>
            ))}
            <Suspense fallback={<p>Loading map…</p>}>
              <ItineraryMap days={plan.days} />
            </Suspense>
          </section>
        </aside>
      </div>
    </section>
  );
}

export default function ItineraryBuilder({ selected, profile, token, onBack }) {
  const placeInput = useRef(null);
  const [base, setBase] = useState("");
  const [place, setPlace] = useState(null);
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
      const plan = await generateItinerary(
        token,
        {
          origin: start.coordinates,
          profile: {
            ...profile,
            travel_month: Number(values.get("month") || profile.travel_month),
          },
          daily_limit_minutes: Math.round(Number(values.get("hours")) * 60),
          daily_allowance_npr: values.get("allowance"),
          visits: selected.map((item) => ({
            destination_id: item.destination_id,
            visit_minutes: values.get(item.destination_id)
              ? Number(values.get(item.destination_id))
              : null,
          })),
        },
        controller.signal,
      );
      if (!controller.signal.aborted)
        setResult({
          plan,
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
        ← Back to ranked stops
      </button>
      <div className="match-heading">
        <h1 tabIndex={-1} ref={heading}>
          Plan your Nepal trip
        </h1>
        <p>
          {profile.trip_days} {profile.trip_days === 1 ? "day" : "days"} · Original budget{" "}
          {npr(profile.budget_max_npr)} · {selected.length} selected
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
            {!profile.travel_month && (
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
                  name={item.destination_id}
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
      {result && <ItineraryView {...result} />}
    </section>
  );
}
