import { useRef, useState } from "react";
import {
  ArrowRight,
  Bike,
  CalendarDays,
  ChevronDown,
  Drum,
  Flower2,
  Footprints,
  Landmark,
  Leaf,
  MapPin,
  Minus,
  MountainSnow,
  PawPrint,
  Plus,
  Soup,
  UsersRound,
  Wallet,
  X,
} from "lucide-react";
import { label, type Destination, type Trip } from "./api";

const interests = [
  ["nature", Leaf],
  ["wildlife", PawPrint],
  ["hiking", Footprints],
  ["trekking", MountainSnow],
  ["culture", Drum],
  ["heritage", Landmark],
  ["pilgrimage", Flower2],
  ["adventure", Bike],
  ["food", Soup],
] as const;

type Props = {
  trip: Trip;
  update: (trip: Trip) => void;
  selected?: Destination;
  clear: () => void;
  submit: () => void;
  pending: boolean;
  error: string;
};

export function TripForm({ trip, update, selected, clear, submit, pending, error }: Props) {
  const note = useRef<HTMLTextAreaElement>(null);
  const [notes, setNotes] = useState(Boolean(trip.preferences));
  const [missing, setMissing] = useState(false);

  function counter(key: "days" | "party_size", name: string, max: number) {
    const Icon = key === "days" ? CalendarDays : UsersRound;
    const change = (value: string) => update({ ...trip, [key]: value });
    const count = Number(trip[key]);
    return (
      <div className="field">
        <label htmlFor={key}>
          <Icon />
          {name}
        </label>
        <div className="counter control">
          <button
            type="button"
            aria-label={`Decrease ${name}`}
            disabled={count <= 1}
            onClick={() => change(String(count - 1))}
          >
            <Minus />
          </button>
          <div>
            <input
              id={key}
              type="number"
              inputMode="numeric"
              required
              min={1}
              max={max}
              value={trip[key]}
              onChange={(e) => change(e.target.value)}
            />
            {key === "days" && (count === 1 ? "day" : "days")}
          </div>
          <button
            type="button"
            aria-label={`Increase ${name}`}
            disabled={count >= max}
            onClick={() => change(String(count + 1))}
          >
            <Plus />
          </button>
        </div>
      </div>
    );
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
      <fieldset disabled={pending}>
        <legend className="sr">Trip details</legend>
        <div className="fields">
          <div className="field">
            <label htmlFor="origin">
              <MapPin />
              Starting from
            </label>
            <div className="control">
              <select
                id="origin"
                value={trip.origin}
                onChange={(e) => update({ ...trip, origin: e.target.value })}
              >
                <option>Kathmandu</option>
              </select>
              <ChevronDown />
            </div>
          </div>
          {counter("days", "Trip length", 30)}
          {counter("party_size", "Travelers", 20)}
          <div className="field">
            <label htmlFor="budget">
              <Wallet />
              Total budget <small>for everyone</small>
            </label>
            <div className="control money">
              <span>NPR</span>
              <input
                id="budget"
                type="number"
                inputMode="numeric"
                required
                min="1"
                max="10000000"
                placeholder="20,000"
                value={trip.budget_npr}
                onChange={(e) => update({ ...trip, budget_npr: e.target.value })}
              />
            </div>
          </div>
        </div>
        <div className="interest-head">
          <h2 id="interests">
            Your interests <small>Pick one or more</small>
          </h2>
        </div>
        <div className="chips" role="group" aria-labelledby="interests">
          {interests.map(([tag, Icon]) => {
            const active = trip.interests.includes(tag);
            return (
              <button
                key={tag}
                type="button"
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
                <Icon />
                {label(tag)}
              </button>
            );
          })}
        </div>
        {notes && (
          <label className="notes">
            Anything else you’d like to do?{" "}
            <small>Optional · English · {trip.preferences.length}/300</small>
            <textarea
              ref={note}
              rows={2}
              maxLength={300}
              placeholder="e.g. Quiet trails and local food markets"
              value={trip.preferences}
              onChange={(e) => update({ ...trip, preferences: e.target.value })}
            />
          </label>
        )}
      </fieldset>
      {(error || missing) && (
        <p className="alert" role="alert">
          {error || "Choose at least one interest."}
        </p>
      )}
      <div className="actions form-actions">
        <button
          type="button"
          className="link"
          aria-expanded={notes}
          onClick={() => {
            setNotes(!notes);
            if (!notes) requestAnimationFrame(() => note.current?.focus());
          }}
        >
          {notes ? <Minus /> : <Plus />}
          {notes ? "Hide note" : trip.preferences ? "Edit note" : "Add a note"}
        </button>
        <button className="primary submit" disabled={pending}>
          {pending ? "Checking trip…" : selected ? "Review trip" : "Find destinations"} <ArrowRight />
        </button>
      </div>
    </form>
  );
}
