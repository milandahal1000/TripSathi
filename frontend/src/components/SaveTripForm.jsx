import { useRef, useState } from "react";
import { accountRequest } from "../services/destinations.js";

export default function SaveTripForm({ token, result }) {
  const key = useRef(null);
  const [saved, setSaved] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const firstStop = result.plan.days.find((day) => day.stops.length)?.stops[0].name;

  async function save(event) {
    event.preventDefault();
    if (busy || saved) return;
    const title = new FormData(event.currentTarget).get("title").trim();
    if (!title) {
      setError("Enter a name for this trip.");
      return;
    }
    key.current ??= crypto.randomUUID();
    setBusy(true);
    setError("");
    try {
      setSaved(
        await accountRequest(token, "/itineraries", {
          method: "POST",
          body: {
            title,
            trip: result.trip,
            start_name: result.startName,
            preview_hash: result.plan.preview_hash,
            save_key: key.current,
          },
        }),
      );
    } catch (cause) {
      setError(cause.message);
    } finally {
      setBusy(false);
    }
  }

  if (saved)
    return (
      <p role="status" className="trip-panel">
        Trip saved. <a href={`#my-trips/${saved.id}`}>Open saved trip</a>
      </p>
    );
  return (
    <form className="catalog-filters save-trip-form" onSubmit={save}>
      <label>
        Trip name
        <input
          name="title"
          maxLength={160}
          required
          defaultValue={firstStop ? `${firstStop} trip` : "My Nepal trip"}
          disabled={busy}
        />
      </label>
      <button type="submit" className="primary-action" disabled={busy}>
        {busy ? "Saving…" : "Save trip"}
      </button>
      {error && (
        <p role="alert" className="auth-error">
          {error}
        </p>
      )}
    </form>
  );
}
