import { useContext, useState } from "react";
import { ArrowLeft, ArrowRight, Bookmark, Trash2 } from "lucide-react";
import { api, useCatalog, type Estimate } from "./api";
import { TripAccount } from "./TripAccount";

type Saved = {
  version: string;
  saved_at: string;
  destination: string;
  days: number;
  party_size: number;
  summary: Estimate;
};

export function SavedTrips({ back, close }: { back: () => void; close: () => void }) {
  const { data, error, retry } = useCatalog<Saved[]>("auth/trips");
  const { markSaved } = useContext(TripAccount);
  const [removing, setRemoving] = useState("");
  const [failure, setFailure] = useState("");

  async function remove(trip: Saved) {
    if (!window.confirm(`Remove this trip to ${trip.destination} from Saved trips?`)) return;
    setFailure("");
    setRemoving(trip.version);
    try {
      await api("auth/trips/" + trip.version, { method: "DELETE", headers: { "X-TripSathi": "1" } });
      markSaved(undefined);
      if (location.hash === "#saved/" + trip.version) location.hash = "home";
      retry();
    } catch (e) {
      setFailure((e as Error).message);
    } finally {
      setRemoving("");
    }
  }

  return (
    <>
      <button className="link" onClick={back}><ArrowLeft /> Your account</button>
      {failure && <p role="alert">{failure}</p>}
      {error ? (
        <p role="alert">{error} <button className="link" onClick={retry}>Try again</button></p>
      ) : !data ? (
        <p role="status">Loading saved trips…</p>
      ) : !data.length ? (
        <div className="empty-trips">
          <Bookmark />
          <strong>No saved trips yet</strong>
          <p>Choose Save trip on an itinerary to keep it here.</p>
          <a className="primary" href="/#plan" onClick={close}>Plan a trip</a>
        </div>
      ) : data.map((trip) => (
        <article className="saved-trip panel" key={trip.version}>
          <small>Saved {new Date(trip.saved_at).toLocaleDateString(undefined, {dateStyle: "medium"})}</small>
          <h3>{trip.destination}</h3>
          <p>{trip.days} {trip.days === 1 ? "day" : "days"} · {trip.party_size} {trip.party_size === 1 ? "traveler" : "travelers"}</p>
          <p>{trip.summary.status === "incomplete" ? "Incomplete estimate" :
            trip.summary.high != null && "Up to NPR " + trip.summary.high.toLocaleString("en-US")}</p>
          <div className="actions">
            <a className="link" href={"/#saved/" + trip.version} onClick={close}>View trip <ArrowRight /></a>
            <button className="link" disabled={!!removing} onClick={() => remove(trip)}>
              <Trash2 /> {removing === trip.version ? "Removing…" : "Remove"}
            </button>
          </div>
        </article>
      ))}
    </>
  );
}
