import { useEffect, useRef, useState } from "react";

import { getDestination, listDestinations } from "../services/destinations.js";

import ItineraryBuilder from "../pages/ItineraryBuilder.jsx";
import { months } from "../services/preferences.js";
import { catalogTags, destinationPhoto } from "../services/catalogPresentation.js";

const provinces = [
  "Bagmati",
  "Gandaki",
  "Karnali",
  "Koshi",
  "Lumbini",
  "Madhesh",
  "Sudurpashchim",
];

function displayStatus(status) {
  return {
    verified: "Verified",
    partly_verified: "Partly verified",
    approximate: "Approximate",
    unknown: "Unknown",
  }[status] ?? "Unknown";
}

function DestinationPhoto({ destination, detail = false }) {
  const photo = destinationPhoto(destination);

  return (
    <div className={`destination-photo${detail ? " destination-photo-detail" : ""}`}>
      {photo ? (
        <img alt={photo.alt} decoding="async" loading="lazy" src={photo.src} />
      ) : (
        <div aria-hidden="true" className="destination-photo-placeholder">
          <svg fill="none" viewBox="0 0 48 40">
            <path d="m3 35 12-17 8 10 7-9 15 16H3Z" />
            <path d="m22 25 5-7 6 7" />
          </svg>
          <span>{destination.province || "Nepal"}</span>
        </div>
      )}
    </div>
  );
}

const maxStops = 20;
const emptyFilters = { query: "", province: "", tag: "", budgetTier: "" };

function TripActions({ destination, trip }) {
  const { id, name_en: name, planning_months: available } = destination;
  const added = trip.stops.some((stop) => stop.destination_id === id);
  const isStart = trip.origin?.id === id;
  return (
    <div className="catalog-trip-actions">
      {available?.length > 0 ? <>
        <p>Visit in {available.map((month) => months[month - 1].slice(0, 3)).join(", ")}</p>
        <button type="button" className="stop-toggle" aria-pressed={added}
          aria-label={`Include ${name} in itinerary`}
          disabled={!added && trip.stops.length >= maxStops}
          onClick={() => trip.toggleStop(destination)}>
          {added ? "✓ Added to itinerary" : "+ Add to itinerary"}
        </button>
      </> : <p>No confirmed months for a visit.</p>}
      {destination.latitude != null && destination.longitude != null && (
        <button type="button" className="start-toggle" aria-pressed={isStart}
          aria-label={`Start trip at ${name}`} onClick={() => trip.toggleStart(destination)}>
          {isStart ? "✓ Starting point" : "Start trip here"}
        </button>
      )}
    </div>
  );
}

function DestinationDetail({ destinationId, onBack, trip }) {
  const [destination, setDestination] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    getDestination(destinationId, controller.signal)
      .then(setDestination)
      .catch((requestError) => {
        if (requestError.name !== "AbortError") setError(requestError.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [destinationId]);

  if (loading) return <p className="catalog-message" role="status">Loading destination details…</p>;
  if (error) {
    return (
      <div className="catalog-message" role="alert">
        <p>{error}</p>
        <button className="text-action" onClick={onBack} type="button">
          Back to destinations
        </button>
      </div>
    );
  }
  if (!destination) return null;

  return (
    <article aria-labelledby="destination-detail-title" className="destination-detail">
      <div className="destination-detail-back">
        <button className="text-action" onClick={onBack} type="button">
          <span aria-hidden="true">←</span> Back to results
        </button>
      </div>
      <div className="destination-detail-cover">
        <DestinationPhoto detail destination={destination} />
        <div className="destination-detail-cover-copy">
          <span className={`data-status status-${destination.data_status}`}>
            {displayStatus(destination.data_status)}
          </span>
          <h3 id="destination-detail-title">{destination.name_en}</h3>
          {destination.name_ne && <p lang="ne">{destination.name_ne}</p>}
        </div>
      </div>

      <div className="destination-detail-body">
        <TripActions destination={destination} trip={trip} />
        <section aria-labelledby="destination-facts-title">
          <div className="detail-section-heading">
            <p className="eyebrow">Destination details</p>
            <h4 id="destination-facts-title">What we know about this place</h4>
          </div>
          <dl className="destination-facts">
            <div>
              <dt>District</dt>
              <dd>{destination.district || "Not recorded"}</dd>
            </div>
            <div>
              <dt>Province</dt>
              <dd>{destination.province || "Not recorded"}</dd>
            </div>
            <div>
              <dt>Budget tier</dt>
              <dd>{destination.daily_budget_tier || "Not recorded"}</dd>
            </div>
            <div>
              <dt>Typical stay</dt>
              <dd>
                {destination.typical_stay_days
                  ? `${destination.typical_stay_days} ${destination.typical_stay_days === 1 ? "day" : "days"}`
                  : "Not recorded"}
              </dd>
            </div>
            <div>
              <dt>Daily cost estimate</dt>
              <dd>
                {destination.estimated_daily_cost_npr == null
                  ? "Unavailable"
                  : `NPR ${Number(destination.estimated_daily_cost_npr).toLocaleString()}`}
              </dd>
            </div>
            <div>
              <dt>Visit duration</dt>
              <dd>
                {destination.visit_duration_minutes == null
                  ? "Unavailable"
                  : `${destination.visit_duration_minutes} minutes`}
              </dd>
            </div>
            <div>
              <dt>Nearest transport hub</dt>
              <dd>{destination.nearest_transport_hub || "Not recorded"}</dd>
            </div>
            <div>
              <dt>Travel from Kathmandu</dt>
              <dd>{destination.travel_from_kathmandu || "Not recorded"}</dd>
            </div>
          </dl>
        </section>

        {destination.tags.length > 0 && (
          <ul aria-label="Destination tags" className="tag-list">
            {destination.tags.map((tag) => (
              <li key={tag}>{tag}</li>
            ))}
          </ul>
        )}

        <section aria-labelledby="provenance-title" className="provenance-panel">
          <div className="detail-section-heading">
            <p className="eyebrow">Data transparency</p>
            <h4 id="provenance-title">Source and notes</h4>
          </div>
          <p>{destination.source_reference || "No source reference recorded."}</p>
          {destination.source_url && (
            <p>
              <a href={destination.source_url} rel="noreferrer" target="_blank">
                Open source
              </a>
            </p>
          )}
          {destination.source_license && <p>License: {destination.source_license}</p>}
          {destination.notes && <p>{destination.notes}</p>}
        </section>
      </div>
    </article>
  );
}

function DestinationCard({ destination, onOpen, trip }) {
  return (
    <article className="destination-card">
      <div className="destination-card-media">
        <DestinationPhoto destination={destination} />
        <span className={`data-status status-${destination.data_status}`}>
          {displayStatus(destination.data_status)}
        </span>
      </div>
      <div className="destination-card-content">
        <div className="destination-card-heading">
          <h3>{destination.name_en}</h3>
          {destination.daily_budget_tier && (
            <span className="budget-tier">{destination.daily_budget_tier}</span>
          )}
        </div>
        {destination.name_ne && <p className="destination-name-ne" lang="ne">{destination.name_ne}</p>}
        <p className="destination-location">
          {[destination.district, destination.province].filter(Boolean).join(", ") ||
            "Location details unavailable"}
        </p>
        {destination.tags.length > 0 && (
          <ul aria-label={`${destination.name_en} tags`} className="tag-list">
            {destination.tags.map((tag) => (
              <li key={tag}>{tag}</li>
            ))}
          </ul>
        )}
        <button
          aria-label={`View details for ${destination.name_en}`}
          className="text-action"
          onClick={() => onOpen(destination.id)}
          type="button"
        >
          View destination details <span aria-hidden="true">→</span>
        </button>
        <TripActions destination={destination} trip={trip} />
      </div>
    </article>
  );
}

export default function DestinationCatalog({ onQueryChange, searchRequest, session, onSignIn }) {
  const [draft, setDraft] = useState(emptyFilters);
  const [stops, setStops] = useState([]);
  const [origin, setOrigin] = useState(null);
  const [planningOnly, setPlanningOnly] = useState(false);
  const [building, setBuilding] = useState(false);
  const planButton = useRef(null);
  const results = useRef(null);
  const [filters, setFilters] = useState(draft);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState(null);

  useEffect(() => {
    if (!searchRequest) return;
    setBuilding(false);
    setPlanningOnly(false);
    setDraft((current) => ({ ...current, query: searchRequest.query }));
    setFilters((current) => ({ ...current, query: searchRequest.query }));
    setPage(1);
    setSelectedId(null);
  }, [searchRequest]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    listDestinations({ ...filters, page, planningOnly }, controller.signal)
      .then((data) => { if (!controller.signal.aborted) setResult(data); })
      .catch((requestError) => {
        if (requestError.name !== "AbortError") setError(requestError.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [filters, page, planningOnly]);

  function submitFilters(event) {
    event.preventDefault();
    setSelectedId(null);
    setPage(1);
    setFilters({ ...draft });
  }

  function changeQuery(value) {
    setDraft((current) => ({ ...current, query: value }));
    onQueryChange?.(value);
  }

  function changeMode(onlyStops) {
    setSelectedId(null);
    setPage(1);
    setPlanningOnly(onlyStops);
  }

  function removeStop(id) {
    setStops((items) => items.filter((stop) => stop.destination_id !== id));
  }

  function toggleStop(item) {
    if (stops.some((stop) => stop.destination_id === item.id)) {
      removeStop(item.id);
    } else if (stops.length < maxStops) {
      setStops([...stops, {
        destination_id: item.id,
        name: item.name_en,
        planning_months: item.planning_months,
      }]);
    }
  }

  function toggleStart(item) {
    if (origin?.id === item.id) {
      setOrigin(null);
      return;
    }
    setOrigin({
      id: item.id, name: item.name_en, area: item.district,
      coordinates: [Number(item.longitude), Number(item.latitude)],
    });
    if (!stops.length) {
      setDraft(emptyFilters);
      setFilters(emptyFilters);
      onQueryChange?.("");
      changeMode(true);
      results.current?.focus();
    }
  }

  function plan() {
    if (session) setBuilding(true);
    else onSignIn(() => setBuilding(true));
  }

  const trip = { stops, origin, toggleStop, toggleStart };
  if (building && session) {
    return <ItineraryBuilder selected={stops} initialPlace={origin}
      defaults={session.user.travel_preferences} token={session.token}
      onBack={() => {
        setBuilding(false);
        requestAnimationFrame(() => planButton.current?.focus());
      }} />;
  }

  return (
    <div className="catalog-content">
      <form aria-label="Search destinations" className="catalog-filters" onSubmit={submitFilters}>
        <div className="filter-panel-heading">
          <h3>Filters</h3>
          <span aria-hidden="true">⌕</span>
        </div>
        <label>
          Search destinations
          <input
            autoComplete="off"
            maxLength={120}
            onChange={(event) => changeQuery(event.target.value)}
            placeholder="Name, district or province"
            value={draft.query}
          />
        </label>
        <label>
          Province
          <select
            onChange={(event) => setDraft((current) => ({ ...current, province: event.target.value }))}
            value={draft.province}
          >
            <option value="">All provinces</option>
            {provinces.map((province) => (
              <option key={province} value={province}>
                {province}
              </option>
            ))}
          </select>
        </label>
        <label>
          Interest tag
          <select
            onChange={(event) => setDraft((current) => ({ ...current, tag: event.target.value }))}
            value={draft.tag}
          >
            <option value="">Any interest</option>
            {catalogTags.map((tag) => (
              <option key={tag} value={tag}>
                {tag}
              </option>
            ))}
          </select>
        </label>
        <label>
          Budget tier
          <select
            onChange={(event) => setDraft((current) => ({ ...current, budgetTier: event.target.value }))}
            value={draft.budgetTier}
          >
            <option value="">Any tier</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>
        <button className="primary-action filter-submit" type="submit">
          Apply filters <span aria-hidden="true">→</span>
        </button>
      </form>

      <div className="catalog-results" ref={results} tabIndex={-1}>
        <div className="catalog-modes" role="group" aria-label="Browse destinations">
          <button type="button" aria-pressed={!planningOnly} onClick={() => changeMode(false)}>All destinations</button>
          <button type="button" aria-pressed={planningOnly} onClick={() => changeMode(true)}>Itinerary stops</button>
        </div>
        {selectedId ? (
          <DestinationDetail destinationId={selectedId} trip={trip} onBack={() => setSelectedId(null)} />
        ) : (
          <>
            {loading && <p className="catalog-message" role="status">Loading destinations…</p>}
            {!loading && error && (
              <div className="catalog-message" role="alert">
                <p>Could not load destinations: {error}</p>
                <p>Check that the API and destination catalog are available, then try again.</p>
              </div>
            )}
            {!loading && !error && result?.items.length === 0 && (
              <p className="catalog-message" role="status">
                No destinations match these filters. Try removing a filter or broadening your search.
              </p>
            )}
            {!loading && !error && result?.items.length > 0 && (
              <>
                <p className="catalog-result-count" role="status">
                  <strong>{result.total}</strong>{" "}
                  {result.total === 1 ? "destination" : "destinations"} in the catalog
                </p>
                <div className="destination-grid">
                  {result.items.map((destination) => (
                    <DestinationCard
                      destination={destination}
                      key={destination.id}
                      trip={trip}
                      onOpen={(id) => { setSelectedId(id); results.current?.focus(); }}
                    />
                  ))}
                </div>
                <nav aria-label="Destination pages" className="catalog-pagination">
                  <button
                    disabled={page <= 1}
                    onClick={() => setPage((current) => current - 1)}
                    type="button"
                  >
                    ← Previous
                  </button>
                  <span>
                    Page {result.page} of {Math.max(result.total_pages, 1)}
                  </span>
                  <button
                    disabled={page >= result.total_pages}
                    onClick={() => setPage((current) => current + 1)}
                    type="button"
                  >
                    Next →
                  </button>
                </nav>
              </>
            )}
          </>
        )}
        {(origin || stops.length > 0) && (
          <section className="catalog-trip" aria-label="Your itinerary stops">
            <div>
              <strong aria-live="polite">{stops.length} of {maxStops} stops selected</strong>
              {!stops.length && <p>Add a stop to plan your trip.</p>}
              <div className="selected-stops">
                {origin && <button type="button" onClick={() => setOrigin(null)}
                  aria-label={`Remove starting point ${origin.name}`}>From {origin.name} ×</button>}
                {stops.map((stop) => <button type="button" key={stop.destination_id}
                  onClick={() => removeStop(stop.destination_id)}
                  aria-label={`Remove ${stop.name} from itinerary`}>{stop.name} ×</button>)}
              </div>
            </div>
            <button className="primary-action" type="button" disabled={!stops.length}
              ref={planButton} onClick={plan}>{session ? "Plan itinerary" : "Sign in to plan itinerary"}</button>
          </section>
        )}
      </div>
    </div>
  );
}
