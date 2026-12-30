import { useState } from "react";
import { ArrowLeft } from "lucide-react";
import type { Choice, Nearby, Plan, Result, StopEdit } from "./api";
import { Photo } from "./Destinations";
import { amount, BudgetBadge, money, Step, time } from "./Itinerary";
import "./revisions.css";

type Props = {
  result: Result;
  uploaded?: boolean;
  plan: Plan;
  places: Nearby[];
  apply: (choice: Choice) => void;
  pending: boolean;
  error: string;
};

const actions = { replace: "Replace an activity", extend: "Add a day", fit: "Use free time" };

function priceChange({ delta, missing }: Choice) {
  if (
    delta.low === null ||
    delta.high === null ||
    (delta.low === 0 && delta.high === 0 && missing.length)
  )
    return "Price to confirm";
  if (delta.low < 0) return "Costs to confirm";
  if (delta.low === 0 && delta.high === 0) return "No extra cost";
  return "+" + amount(delta) + (missing.length ? " in known costs" : "");
}

export function Revisions({ result, uploaded, plan, places, apply, pending, error }: Props) {
  const [placeId, setPlaceId] = useState(places[0].id);
  const [ticket, setTicket] = useState("");
  const [action, setAction] = useState<StopEdit["action"]>();
  const place = places.find((p) => p.id === placeId)!;
  const choices = place.choices.filter((c) => (c.edit.ticket_id ?? "") === ticket);
  const choice = choices.find((c) => c.edit.action === action) ?? choices[0];
  const name = result.destination?.split(" · ")[0];
  return (
    <section className="wrap page revisions">
      <a className="link" href="#itinerary">
        <ArrowLeft /> Back to itinerary
      </a>
      <div className="section-head">
        <div>
          <h1>Nearby stops in {name}</h1>
          <p>
            {result.days} {result.days === 1 ? "day" : "days"} · {result.party_size}{" "}
            {result.party_size === 1 ? "traveler" : "travelers"} · Budget {money(result.budget_npr)}
          </p>
        </div>
      </div>
      <div className="revision-grid">
        <div className="review">
          <div className="panel place-choice">
            <Photo id={result.destination_id!} uploaded={uploaded} />
            <div>
              <label>
                Nearby stop
                <select
                  disabled={pending}
                  value={place.id}
                  onChange={(e) => {
                    setPlaceId(e.target.value);
                    setTicket("");
                    setAction(undefined);
                  }}
                >
                  {places.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
              <p>{place.access}</p>
            </div>
          </div>
          {!!place.tickets.length && (
            <label>
              Return cable car ticket per traveler
              <select value={ticket} disabled={pending} onChange={(e) => setTicket(e.target.value)}>
                <option value="">Mixed group or unsure</option>
                {place.tickets.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name} · {t.price === null ? "Check price" : money(t.price)}
                  </option>
                ))}
              </select>
              <small>Choose a rate only if everyone qualifies. The 4WD costs extra.</small>
            </label>
          )}
          {place.reason && (
            <p className={choice ? "constraint" : "alert"} role="status">
              {place.reason}
            </p>
          )}
          {choice ? (
            <>
              <fieldset disabled={pending}>
                <legend>How would you like to fit it in?</legend>
                {choices.map((c) => (
                  <label key={c.edit.action} className="panel option">
                    <input
                      type="radio"
                      name="action"
                      checked={c === choice}
                      onChange={() => setAction(c.edit.action)}
                    />
                    <span>
                      <span className="cost-row">
                        <strong>{actions[c.edit.action]}</strong>
                        <span className="rank">{priceChange(c)}</span>
                      </span>
                      <span className="effect">
                        Day {c.day.day} · {time(c.start)} – {time(c.end)} ·{" "}
                        {c.replaces ? "Replaces " + c.replaces : "Keeps all your current stops"}
                      </span>
                      <span className="effect">
                        {c.days === result.days
                          ? "Same return on day "
                          : "Extra night and meals. Return on day "}
                        {c.days}
                      </span>
                    </span>
                  </label>
                ))}
              </fieldset>
              <div className="confirm panel">
                <div className="cost-row">
                  <strong>
                    {choice.missing.length ? "New known costs" : "New trip total"} ·{" "}
                    {amount(choice.summary)}
                  </strong>
                  <BudgetBadge estimate={choice.summary} />
                </div>
                {choice.missing.length > 0 && (
                  <p>Still to confirm — {choice.missing.join(", ")}. These costs are excluded.</p>
                )}
                {choice.summary.status !== "unavailable" && choice.summary.shortfall > 0 && (
                  <p className="risk">At least {money(choice.summary.shortfall)} over your budget.</p>
                )}
                {choice.summary.status !== "unavailable" && choice.summary.possible_overrun !== null && (
                  <p className="risk">
                    The upper estimate is {money(choice.summary.possible_overrun)} over budget.
                  </p>
                )}
                {error && (
                  <p className="risk" role="alert">
                    {error}
                  </p>
                )}
                <div className="actions">
                  <a className="link" href="#itinerary">
                    Cancel
                  </a>
                  <button className="primary" disabled={pending} onClick={() => apply(choice)}>
                    {pending ? "Updating…" : "Confirm update"}
                  </button>
                </div>
              </div>
            </>
          ) : (
            !place.reason && (
              <p className="alert">This ticket or schedule is unavailable. Choose a different option.</p>
            )
          )}
        </div>
        <div className="compare">
          {choice && (
            <div className="panel day preview" aria-live="polite">
              <div className="day-head">
                <span className="rank">Preview · Day {choice.day.day}</span>
                <h2>{choice.day.title}</h2>
              </div>
              <ol className="steps">
                {choice.day.events.map((e) => (
                  <Step key={e.start} event={e} />
                ))}
              </ol>
            </div>
          )}
          <aside className="panel current">
            <h2>Your current schedule</h2>
            <p>Nothing changes until you confirm.</p>
            {plan.days.map((d) => (
              <div key={d.day} className="cost-row">
                <span>
                  Day {d.day} · {d.title}
                </span>
                {d.low !== null && (
                  <small>
                    {d.simulated ? "Simulated " : d.incomplete && "Known "}
                    {amount(d)}
                  </small>
                )}
              </div>
            ))}
            <div className="cost-row">
              <strong>
                {plan.summary.simulated
                  ? plan.summary.unresolved?.length
                    ? "Simulated subtotal"
                    : "Simulated total"
                  : plan.summary.status === "incomplete"
                    ? "Known costs"
                    : "Trip total"}
              </strong>
              <strong>{amount(plan.summary)}</strong>
            </div>
            <BudgetBadge estimate={plan.summary} />
          </aside>
        </div>
      </div>
    </section>
  );
}
