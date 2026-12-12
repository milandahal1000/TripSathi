import { useId, useState } from "react";
import { accountRequest } from "../services/destinations.js";

export default function RecommendationRating({ item, token }) {
  const group = useId();
  const [stars, setStars] = useState(item.your_rating ?? null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function rate(value) {
    setBusy(true);
    setError("");
    try {
      const updated = await accountRequest(token, "/ratings", {
        method: "POST",
        body: {
          destination_id: item.destination_id,
          stars: value,
        },
      });
      setStars(updated.stars);
    } catch (cause) {
      setError(cause.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <fieldset className="recommendation-rating" disabled={busy}>
      <legend>Rate this recommendation</legend>
      <div className="star-options">
        {[0, 1, 2, 3, 4, 5].map((value) => (
          <label key={value} className={stars !== null && value <= stars ? "filled" : ""}>
            <input
              type="radio"
              name={group}
              value={value}
              checked={stars === value}
              onChange={() => rate(value)}
              aria-label={`${value} ${value === 1 ? "star" : "stars"} for ${item.name}`}
            />
            <span aria-hidden="true">
              {value === 0 ? "0" : stars !== null && value <= stars ? "★" : "☆"}
            </span>
          </label>
        ))}
      </div>
      <small aria-live="polite">
        {busy ? "Saving…" : stars === null ? "Unrated" : `Your rating: ${stars} / 5`}
      </small>
      {error && <p role="alert">{error}</p>}
    </fieldset>
  );
}
