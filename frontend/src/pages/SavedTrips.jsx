import { useEffect, useRef, useState } from "react";
import Brand from "../components/Brand.jsx";
import ItineraryView from "../components/ItineraryView.jsx";
import { accountRequest } from "../services/destinations.js";
import { destinationPhoto } from "../services/catalogPresentation.js";

const pageSize = 12;
const npr = (amount) => `NPR ${Number(amount).toLocaleString("en-NP")}`;

function DeleteTrip({ trip, token, onClose, onDeleted }) {
  const dialog = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const previous = document.activeElement;
    const modal = dialog.current;
    modal.showModal();
    return () => {
      modal.close();
      previous?.focus();
    };
  }, []);
  async function remove() {
    setBusy(true);
    setError("");
    try {
      await accountRequest(token, `/itineraries/${trip.id}`, { method: "DELETE" });
      onDeleted();
    } catch (cause) {
      setError(cause.message);
      setBusy(false);
    }
  }
  return (
    <dialog
      ref={dialog}
      className="trip-delete-dialog"
      aria-labelledby="delete-heading"
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onClose();
      }}
    >
      <h2 id="delete-heading">Delete saved itinerary?</h2>
      <p>“{trip.title}” will be removed from My trips.</p>
      {error && <p role="alert">{error}</p>}
      <div className="saved-trip-actions">
        <button type="button" autoFocus onClick={onClose} disabled={busy}>
          Keep trip
        </button>
        <button type="button" onClick={remove} disabled={busy}>
          {busy ? "Deleting…" : "Delete trip"}
        </button>
      </div>
    </dialog>
  );
}

export default function SavedTrips({ session, tripId, onSignIn, onSignOut }) {
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [response, setResponse] = useState(null);
  const [confirm, setConfirm] = useState(null);
  const heading = useRef(null);
  const token = session?.token;
  const path = tripId
    ? `/itineraries/${tripId}`
    : `/itineraries?offset=${offset}&limit=${pageSize}`;
  useEffect(() => {
    heading.current?.focus();
  }, [tripId]);
  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    accountRequest(token, path, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) setResponse({ path, revision, data });
      })
      .catch((cause) => {
        if (!controller.signal.aborted) setResponse({ path, revision, error: cause.message });
      });
    return () => controller.abort();
  }, [token, path, revision]);
  const current = response?.path === path && response.revision === revision ? response : null;
  const data = current?.data;
  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="header-inner">
          <Brand />
          <a href="#destinations">Explore destinations</a>
          {session && <a href="#profile">Profile</a>}
          {session && (
            <button type="button" className="header-auth-action" onClick={onSignOut}>
              Sign out
            </button>
          )}
        </div>
      </header>
      <main className="recommendations saved-trips">
        {tripId && (
          <a className="trip-back" href="#my-trips">
            ← All saved trips
          </a>
        )}
        <div className="saved-trip-heading">
          <h1 tabIndex={-1} ref={heading}>
            {tripId ? data?.title || "Saved itinerary" : "My saved trips"}
          </h1>
          {!tripId && session && (
            <a className="primary-action" href="#recommendations">
              Plan new trip
            </a>
          )}
        </div>
        {!session ? (
          <button className="primary-action" type="button" onClick={onSignIn}>
            Sign in to view your trips
          </button>
        ) : !current ? (
          <p role="status">Loading saved trips…</p>
        ) : current.error ? (
          <div role="alert">
            <p>{current.error}</p>
            <button onClick={() => setRevision((n) => n + 1)}>Retry</button>
          </div>
        ) : tripId ? (
          <>
            {data.plan ? (
              <ItineraryView plan={data.plan} startName={data.start_name} />
            ) : (
              <section className="trip-panel">
                <h2>Recorded trip details</h2>
                <p>
                  {data.trip_days} days · Budget {npr(data.budget_npr)}
                </p>
                {data.historical_stops.map((stop, i) => (
                  <p key={i}>
                    Day {stop.day_number} · {stop.name}
                    {stop.visit_minutes != null && ` · ${stop.visit_minutes} min visiting`}
                    {stop.travel_minutes != null && ` · ${stop.travel_minutes} min driving`}
                  </p>
                ))}
              </section>
            )}
          </>
        ) : (
          <>
            {!data.items.length && (
              <p className="trip-panel">
                Your saved trips will appear here. Generate an itinerary and select Save trip.
              </p>
            )}
            <div className="saved-trip-grid">
              {data.items.map((trip) => {
                const photo = trip.first_stop && destinationPhoto({ name_en: trip.first_stop });
                return (
                  <article className="saved-trip-card" key={trip.id}>
                    {photo && <img src={photo.src} alt={photo.alt} loading="lazy" />}
                    <div>
                      <h2>{trip.title}</h2>
                      <p>
                        {trip.trip_days} {trip.trip_days === 1 ? "day" : "days"} ·{" "}
                        {new Date(2000, trip.travel_month - 1, 1).toLocaleString("en", {
                          month: "long",
                        })}
                      </p>
                      {trip.estimated_total_cost_npr != null && (
                        <p>Estimated expenses · {npr(trip.estimated_total_cost_npr)}</p>
                      )}
                      <div className="saved-trip-actions">
                        <a href={`#my-trips/${trip.id}`}>View itinerary</a>
                        <button
                          type="button"
                          aria-label={`Delete ${trip.title}`}
                          onClick={() => setConfirm(trip)}
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
            <div className="saved-trip-actions">
              {offset > 0 && (
                <button onClick={() => setOffset((n) => n - pageSize)}>Previous trips</button>
              )}
              {data.has_more && (
                <button onClick={() => setOffset((n) => n + pageSize)}>Next trips</button>
              )}
            </div>
          </>
        )}
        {confirm && (
          <DeleteTrip
            trip={confirm}
            token={token}
            onClose={() => setConfirm(null)}
            onDeleted={() => {
              setConfirm(null);
              if (offset && data.items.length === 1) setOffset((n) => n - pageSize);
              setRevision((n) => n + 1);
              heading.current?.focus();
            }}
          />
        )}
      </main>
    </div>
  );
}
