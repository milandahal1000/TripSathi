import { useState } from "react";
import { ArrowRight, Check, MapPin, UserRound, UsersRound, X } from "lucide-react";
import { label, type Destination, type Trip } from "./api";

const interests = [
  "hiking",
  "trekking",
  "nature",
  "wildlife",
  "culture",
  "heritage",
  "pilgrimage",
  "adventure",
  "food",
];

type Props = {
  trip: Trip;
  update: (trip: Trip) => void;
  selected?: Pick<Destination, "name">;
  clear: () => void;
  submit: () => void;
  pending: boolean;
  error: string;
};

export function TripForm({ trip, update, selected, clear, submit, pending, error }: Props) {
  const [missing, setMissing] = useState(false);
  const [solo, setSolo] = useState(trip.party_size === "1");
  const [group, setGroup] = useState(solo ? "2" : trip.party_size);
  function setParty(single: boolean) {
    if (single === solo) return;
    if (single) setGroup(trip.party_size);
    setSolo(single);
    update({ ...trip, party_size: single ? "1" : group });
  }
  return (
    <form
      className="trip panel"
      onSubmit={(event) => {
        event.preventDefault();
        if (!trip.interests.length) {
          setMissing(true);
          event.currentTarget.querySelector<HTMLButtonElement>(".chips button")?.focus();
          return;
        }
        submit();
      }}
    >
      {selected && (
        <div className="selected">
          <MapPin /> Destination <strong>{selected.name}</strong>
          <button type="button" disabled={pending} aria-label="Remove destination" onClick={clear}>
            <X />
          </button>
        </div>
      )}
      <fieldset className="fields" disabled={pending}>
        <legend className="sr">Trip details</legend>
        <div className="pair">
          <label>
            Starting city
            <span className="origin">
              <MapPin />
              <select value={trip.origin} onChange={(e) => update({ ...trip, origin: e.target.value })}>
                <option>Kathmandu</option>
              </select>
            </span>
            <small>Departures are available from Kathmandu.</small>
          </label>
          <label>
            Trip length
            <select value={trip.days} onChange={(e) => update({ ...trip, days: e.target.value })}>
              {Array.from({ length: 30 }, (_, i) => (
                <option key={i} value={i + 1}>
                  {i === 0
                    ? "1 day (day trip)"
                    : i + 1 + " days / " + i + (i === 1 ? " night" : " nights")}
                </option>
              ))}
            </select>
            <small>Includes outbound and return travel.</small>
          </label>
        </div>
        <div className="pair divided">
          <div>
            <span id="party">Who is traveling?</span>
            <div className="party" role="group" aria-labelledby="party">
              <button type="button" aria-pressed={solo} onClick={() => setParty(true)}>
                <UserRound /> Solo
              </button>
              <button type="button" aria-pressed={!solo} onClick={() => setParty(false)}>
                <UsersRound /> Group
              </button>
            </div>
          </div>
          {!solo && (
            <label>
              Party size (travelers)
              <input
                type="number"
                min="2"
                max="20"
                inputMode="numeric"
                required
                value={trip.party_size}
                onChange={(e) => update({ ...trip, party_size: e.target.value })}
              />
              <small>Total number of travelers in your group.</small>
            </label>
          )}
          <label className="budget">
            {solo ? "Total budget (NPR)" : "Total budget for the entire group (NPR)"}
            <span className="money">
              <span>NPR</span>
              <input
                type="number"
                min="1"
                max="10000000"
                inputMode="numeric"
                required
                value={trip.budget_npr}
                placeholder="60,000"
                onChange={(e) => update({ ...trip, budget_npr: e.target.value })}
              />
            </span>
            <small>
              {solo
                ? "For your entire trip."
                : "For all travelers combined, including meals and transport."}
            </small>
          </label>
        </div>
        <div className="divided" role="group" aria-labelledby="interests">
          <span id="interests">
            Interests <span className="desktop">(Select one or more)</span>
          </span>
          <div className="chips">
            {interests.map((tag) => {
              const active = trip.interests.includes(tag);
              return (
                <button
                  type="button"
                  key={tag}
                  aria-pressed={active}
                  onClick={() => {
                    setMissing(false);
                    update({
                      ...trip,
                      interests: active
                        ? trip.interests.filter((t) => t !== tag)
                        : [...trip.interests, tag],
                    });
                  }}
                >
                  {active && <Check />}
                  {label(tag)}
                </button>
              );
            })}
          </div>
          {missing && (
            <p className="alert" role="alert">
              Choose at least one interest.
            </p>
          )}
        </div>
        <label className="divided">
          <span>
            <span className="desktop">Anything specific you’d like to do? </span>
            <span className="compact">Short request </span>(Optional)
          </span>
          <textarea
            rows={2}
            maxLength={300}
            value={trip.preferences}
            placeholder="I’d like to see wildlife and explore by boat."
            onChange={(e) => update({ ...trip, preferences: e.target.value })}
          />
          <small>English · {trip.preferences.length}/300</small>
        </label>
      </fieldset>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      <div className="actions">
        <a className="link" href="#home">
          Back to home
        </a>
        <button className="primary" disabled={pending}>
          {pending ? "Checking trip…" : selected ? "Build itinerary" : "Find destinations"} <ArrowRight />
        </button>
      </div>
    </form>
  );
}
