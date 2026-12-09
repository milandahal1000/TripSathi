import { useEffect, useState } from "react";

import { getDestination, listDestinations } from "../services/destinations.js";

const catalogTags = [
  "adventure",
  "cultural",
  "hidden gem",
  "nature",
  "religious",
  "trekking",
  "wildlife",
];

function displayStatus(status) {
  return {
    verified: "Verified",
    partly_verified: "Partly verified",
    approximate: "Approximate",
    unknown: "Unknown",
  }[status] ?? "Unknown";
}

function DestinationDetail({ destinationId, onBack }) {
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

  if (loading) return <p role="status">Loading destination details…</p>;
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
      <button className="text-action" onClick={onBack} type="button">
        ← Back to results
      </button>
      <div className="destination-detail-heading">
        <div>
          <p className="eyebrow">Destination details</p>
          <h3 id="destination-detail-title">{destination.name_en}</h3>
          {destination.name_ne && <p lang="ne">{destination.name_ne}</p>}
        </div>
        <span className={`data-status status-${destination.data_status}`}>
          {displayStatus(destination.data_status)}
        </span>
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
      {destination.tags.length > 0 && (
        <ul aria-label="Destination tags" className="tag-list">
          {destination.tags.map((tag) => (
            <li key={tag}>{tag}</li>
          ))}
        </ul>
      )}
      <div className="provenance-panel">
        <h4>Source and notes</h4>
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
      </div>
    </article>
  );
}

function DestinationCard({ destination, onOpen }) {
  return (
    <article className="destination-card">
      <div className="destination-card-topline">
        <span className={`data-status status-${destination.data_status}`}>
          {displayStatus(destination.data_status)}
        </span>
        {destination.daily_budget_tier && (
          <span className="budget-tier">{destination.daily_budget_tier} budget</span>
        )}
      </div>
      <h3>{destination.name_en}</h3>
      {destination.name_ne && <p className="destination-name-ne" lang="ne">{destination.name_ne}</p>}
      <p className="destination-location">
        {[destination.district, destination.province].filter(Boolean).join(", ") ||
          "Location details unavailable"}
      </p>
      <ul aria-label={`${destination.name_en} tags`} className="tag-list">
        {destination.tags.map((tag) => (
          <li key={tag}>{tag}</li>
        ))}
      </ul>
      <button
        aria-label={`View details for ${destination.name_en}`}
        className="text-action"
        onClick={() => onOpen(destination.id)}
        type="button"
      >
        View details <span aria-hidden="true">→</span>
      </button>
    </article>
  );
}

export default function DestinationCatalog() {
  const [draft, setDraft] = useState({ query: "", province: "", tag: "", budgetTier: "" });
  const [filters, setFilters] = useState(draft);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    listDestinations({ ...filters, page }, controller.signal)
      .then(setResult)
      .catch((requestError) => {
        if (requestError.name !== "AbortError") setError(requestError.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [filters, page]);

  function submitFilters(event) {
    event.preventDefault();
    setSelectedId(null);
    setPage(1);
    setFilters({ ...draft });
  }

  return (
    <div className="catalog-content">
      <form aria-label="Search destinations" className="catalog-filters" onSubmit={submitFilters}>
        <label>
          Search destinations
          <input
            autoComplete="off"
            maxLength={120}
            onChange={(event) => setDraft({ ...draft, query: event.target.value })}
            placeholder="Name, district or province"
            value={draft.query}
          />
        </label>
        <label>
          Province
          <input
            maxLength={120}
            onChange={(event) => setDraft({ ...draft, province: event.target.value })}
            placeholder="Any province"
            value={draft.province}
          />
        </label>
        <label>
          Interest tag
          <select onChange={(event) => setDraft({ ...draft, tag: event.target.value })} value={draft.tag}>
            <option value="">Any tag</option>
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
            onChange={(event) => setDraft({ ...draft, budgetTier: event.target.value })}
            value={draft.budgetTier}
          >
            <option value="">Any tier</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>
        <button className="primary-action filter-submit" type="submit">
          Search catalog <span aria-hidden="true">→</span>
        </button>
      </form>

      {selectedId ? (
        <DestinationDetail destinationId={selectedId} onBack={() => setSelectedId(null)} />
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
                {result.total} {result.total === 1 ? "destination" : "destinations"} in the catalog
              </p>
              <div className="destination-grid">
                {result.items.map((destination) => (
                  <DestinationCard
                    destination={destination}
                    key={destination.id}
                    onOpen={setSelectedId}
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
    </div>
  );
}
