import { useContext, useState } from "react";
import { ArrowRight, Bookmark, Plus, Trash2 } from "lucide-react";
import { api, useCatalog, type Estimate } from "./api";
import { Photo } from "./Destinations";
import { amount } from "./Itinerary";
import { TripAccount } from "./TripAccount";
import "./saved-trips.css";

type Saved = {
  version: string;
  saved_at: string;
  destination: string;
  destination_id: string;
  days: number;
  party_size: number;
  summary: Estimate;
};

export function SavedTrips() {
  const { email, signIn } = useContext(TripAccount);
  return (
    <section className="wrap page saved-trips">
      <div className="section-head">
        <div>
          <h1>Saved trips</h1>
          <p>Revisit your itineraries and the costs you saved with them.</p>
        </div>
        <a href="#plan" className="secondary">
          <Plus /> Plan a trip
        </a>
      </div>
      {email === undefined ? (
        <p role="status">Checking your account…</p>
      ) : email ? (
        <TripList key={email} />
      ) : (
        <button className="primary" onClick={() => signIn()}>
          Sign in to see saved trips
        </button>
      )}
    </section>
  );
}

function TripList() {
  const { data, error, retry } = useCatalog<Saved[]>("auth/trips");
  const { email, saved, markSaved } = useContext(TripAccount);
  const [removing, setRemoving] = useState("");
  const [failure, setFailure] = useState("");

  async function remove(trip: Saved) {
    if (!window.confirm(`Remove this trip to ${trip.destination} from Saved trips?`)) return;
    setFailure("");
    setRemoving(trip.version);
    try {
      await api("auth/trips/" + trip.version, { method: "DELETE", headers: { "X-TripSathi": "1" } });
      if (saved === email + "/" + trip.version) markSaved(undefined);
      retry();
    } catch (e) {
      setFailure((e as Error).message);
    } finally {
      setRemoving("");
    }
  }

  if (error)
    return (
      <p role="alert">
        {error}{" "}
        <button className="link" onClick={retry}>
          Try again
        </button>
      </p>
    );
  if (!data) return <p role="status">Loading saved trips…</p>;
  if (!data.length)
    return (
      <div className="panel empty-trips">
        <Bookmark />
        <h2>No saved trips yet</h2>
        <p>
          Build an itinerary and choose <strong>Save plan</strong> to keep it here.
        </p>
        <a className="primary" href="#destinations">
          Explore destinations <ArrowRight />
        </a>
      </div>
    );
  return (
    <>
      {failure && (
        <p className="alert" role="alert">
          {failure}
        </p>
      )}
      <div className="saved-grid">
        {data.map((trip) => (
          <article className="saved-trip panel" key={trip.version}>
            <Photo id={trip.destination_id} />
            <div>
              <small>
                Saved {new Date(trip.saved_at).toLocaleDateString(undefined, { dateStyle: "medium" })}
              </small>
              <h2>{trip.destination}</h2>
              <p>
                {trip.days} {trip.days === 1 ? "day" : "days"} · {trip.party_size}{" "}
                {trip.party_size === 1 ? "traveler" : "travelers"}
              </p>
              <strong>
                {trip.summary.simulated
                  ? "Simulated estimate · " + amount(trip.summary)
                  : trip.summary.status === "incomplete"
                    ? "Incomplete estimate"
                    : amount(trip.summary)}
              </strong>
            </div>
            <div className="actions">
              <a className="link" href={"#saved/" + trip.version}>
                View trip <ArrowRight />
              </a>
              <button className="link" disabled={!!removing} onClick={() => remove(trip)}>
                <Trash2 /> {removing === trip.version ? "Removing…" : "Remove"}
              </button>
            </div>
          </article>
        ))}
      </div>
    </>
  );
}
