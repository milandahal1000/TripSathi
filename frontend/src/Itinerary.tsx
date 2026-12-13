import { useState } from "react";
import {
  BedDouble,
  Bus,
  CalendarDays,
  ChevronDown,
  Footprints,
  Printer,
  Trees,
  MapPin,
} from "lucide-react";
import { label, type Amount, type Estimate, type Plan, type Result, type Trip } from "./api";
import { Source } from "./Destinations";
import "./itinerary.css";

const icons = { transport: Bus, stay: BedDouble, walk: Footprints, activity: Trees, free: MapPin };
const labels = {
  within: "Within budget",
  over: "Over budget",
  range: "May exceed budget",
  incomplete: "Incomplete estimate",
  unavailable: "Timing unavailable",
};

export function money(value: number) {
  return "NPR " + value.toLocaleString("en-US");
}
export function amount({ low, high }: Amount) {
  if (low == null || high == null) return "Quote needed";
  return money(low) + (high === low ? "" : "–" + high.toLocaleString("en-US"));
}
export function BudgetBadge({ estimate }: { estimate: Estimate }) {
  return <span className={"budget-badge " + estimate.status}>{labels[estimate.status]}</span>;
}

function Breakdown({ plan, result }: { plan: Plan; result: Result }) {
  const estimate = plan.summary;
  const partial = estimate.status === "incomplete";
  const [expanded, setExpanded] = useState(false);
  const group = result.party_size > 1;
  if (estimate.status === "unavailable") return null;
  return (
    <aside className="breakdown panel">
      <div className="mobile-total">
        <div>
          <small>
            {partial ? "Known costs" : "Party estimate"} · {result.party_size}{" "}
            {group ? "travelers" : "traveler"}
          </small>
          <strong>{amount(estimate)}</strong>
          {!expanded && !partial && <BudgetBadge estimate={estimate} />}
        </div>
        <button
          className="secondary"
          aria-expanded={expanded}
          aria-controls="costs"
          onClick={() => setExpanded(!expanded)}
        >
          Breakdown <ChevronDown />
        </button>
      </div>
      <div id="costs" className={expanded ? "expanded" : ""}>
        <div className="cost-row">
          <h2>Cost breakdown</h2>
          <BudgetBadge estimate={estimate} />
        </div>
        <p>
          Estimates for {result.party_size} {group ? "travelers" : "traveler"}. Select a cost to see the
          rates.
        </p>
        {plan.charges.map((category) => (
          <details key={category.name} className="category">
            <summary>
              <span>
                <ChevronDown />
                {category.name}
              </span>
              <strong>
                {amount(category)}
                {category.incomplete && category.low !== null && " + quote"}
              </strong>
            </summary>
            {category.lines.map((line) => (
              <div className="rate" key={line.name}>
                <strong>{line.name}</strong>
                {line.reason ? (
                  <p>{line.reason}</p>
                ) : (
                  <>
                    <p>
                      {line.quantity} × {amount({ low: line.rate_low, high: line.rate_high })} ={" "}
                      {amount(line)}
                    </p>
                    <small>
                      {line.unit}
                      {line.capacity && " · Up to " + line.capacity + " people each"}
                    </small>
                  </>
                )}
                <div>
                  {line.evidence} {line.checked_on && " · Checked " + line.checked_on}{" "}
                  {line.source_url && <Source url={line.source_url} />}
                </div>
              </div>
            ))}
          </details>
        ))}
        <div className="totals" aria-live="polite">
          <div className="cost-row">
            <span>{partial ? "Known costs" : group ? "Total group cost" : "Total trip cost"}</span>
            <strong>{amount(estimate)}</strong>
          </div>
          {group && estimate.low !== null && (
            <div className="cost-row">
              <span>Per traveler</span>
              <b>{amount({ low: estimate.per_person_low, high: estimate.per_person_high })}</b>
            </div>
          )}
          <div className="cost-row">
            <span>Your budget</span>
            <b>{money(result.budget_npr)}</b>
          </div>
          {estimate.remaining !== null && (
            <div className="cost-row">
              <span>Left at upper estimate</span>
              <b>{money(estimate.remaining)}</b>
            </div>
          )}
          {estimate.shortfall > 0 && (
            <div className="cost-row risk">
              <span>Short by at least</span>
              <b>{money(estimate.shortfall)}</b>
            </div>
          )}
          {estimate.possible_overrun !== null && (
            <div className="cost-row risk">
              <span>Possible overrun</span>
              <b>{money(estimate.possible_overrun)}</b>
            </div>
          )}
          {partial && <p className="risk">Missing charges are excluded. The final cost is unknown.</p>}
        </div>
        <p>
          Planning estimates only. Confirm starting prices, room occupancy and inclusions before
          booking.
        </p>
        <button className="primary print" onClick={() => window.print()}>
          <Printer /> Print or save PDF
        </button>
      </div>
    </aside>
  );
}

type Props = {
  result: Result;
  plan: Plan;
  trip: Trip;
  previous?: Result;
  changeEntry: (id: string) => void;
  pending: boolean;
  error: string;
  switchTransport: () => void;
  reset: () => void;
};

export function Itinerary({
  result,
  plan,
  trip,
  previous,
  pending,
  error,
  switchTransport,
  changeEntry,
  reset,
}: Props) {
  const estimate = plan.summary;
  const blocked = estimate.status === "unavailable";
  const gaps = plan.charges.flatMap((c) =>
    c.lines.filter((line) => line.reason).map((line) => line.name),
  );
  return (
    <div className="wrap page itinerary">
      <div className="section-head">
        <div>
          <div className="meta">
            <span className="eyebrow">Prototype estimates</span>
            <span>
              {result.days} {result.days === 1 ? "day" : "days"} · {result.party_size}{" "}
              {result.party_size === 1 ? "traveler" : "travelers"} ·{" "}
              {blocked ? "From" : "Round trip from"} {result.origin}
            </span>
          </div>
          <h1>
            {result.origin} to {result.destination?.split(" · ")[0]} itinerary
          </h1>
        </div>
        <a className="secondary" href="#plan">
          <CalendarDays /> Edit trip
        </a>
      </div>
      {blocked ? (
        <div role="alert" className="alert">
          <h2>We can’t schedule this trip yet</h2>
          <p>{estimate.reason}</p>
        </div>
      ) : (
        <div className="plan-grid">
          <Breakdown plan={plan} result={result} />
          <section className="timeline" aria-label="Day-by-day itinerary">
            {plan.entry_options.length > 0 && (
              <label className="admission panel">
                Admission rate for the whole party
                <select
                  disabled={pending}
                  value={result.entry_id ?? ""}
                  onChange={(event) => changeEntry(event.target.value)}
                >
                  <option value="">Mixed group or unconfirmed</option>
                  {plan.entry_options.map((o) => (
                    <option value={o.id} key={o.id}>
                      {o.category}
                    </option>
                  ))}
                </select>
                <small>
                  Choose a rate only if everyone qualifies. Otherwise confirm charges at the gate.
                </small>
                {error && (
                  <span role="alert" className="risk">
                    {error}
                  </span>
                )}
              </label>
            )}
            {gaps.length > 0 && (
              <div role="alert" className="alert">
                <strong>Incomplete estimate</strong>
                <p>Confirm charges for {gaps.join(", ")}. See the cost breakdown for details.</p>
              </div>
            )}
            {plan.days.map((day) => (
              <article key={day.day} className="panel day">
                <div className="day-head">
                  <span className="rank">Day {day.day}</span>
                  <h2>{day.title}</h2>
                  <small>
                    {day.low !== null && (day.incomplete ? "Known " : "Est. ")}
                    {amount(day)}
                  </small>
                </div>
                {day.events.map((event) => {
                  const Icon = icons[event.kind];
                  return (
                    <div key={event.start} className="event">
                      <time dateTime={event.start}>
                        {event.start}
                        {event.end && "–" + event.end}
                      </time>
                      <div>
                        <h3>
                          <Icon aria-hidden="true" />
                          {event.name}
                        </h3>
                        {event.note && <p>{event.note}</p>}
                      </div>
                    </div>
                  );
                })}
              </article>
            ))}
            <p>
              All times are local to Nepal. Walking and check-in times are allowances. Confirm
              departures and opening hours for your dates.
            </p>
            {plan.can_switch && (
              <div className="transport-choice">
                <button className="secondary" disabled={pending} onClick={switchTransport}>
                  {pending ? "Updating…" : plan.car ? "Use outbound bus" : "Use private car outbound"}
                </button>
                <small>Return by bus in either case.</small>
              </div>
            )}
            {plan.can_switch && error && (
              <p className="alert" role="alert">
                {error}
              </p>
            )}
            {previous?.plan && previous.plan.summary.low != null && (
              <p role="status">
                Previous {previous.plan.summary.status === "incomplete" ? "known costs" : "estimate"} ·{" "}
                {previous.plan.car !== plan.car &&
                  (previous.plan.car ? "Private car outbound · " : "Bus outbound · ")}
                {amount(previous.plan.summary)} · {previous.days} {previous.days === 1 ? "day" : "days"}{" "}
                · {previous.party_size} {previous.party_size === 1 ? "traveler" : "travelers"} ·{" "}
                {money(previous.budget_npr)} budget
              </p>
            )}
          </section>
        </div>
      )}
      <section className="request panel">
        <h2>Your trip preferences</h2>
        <p className="summary">
          {result.origin} · {result.days} {result.days === 1 ? "day" : "days"} · {result.party_size}{" "}
          {result.party_size === 1 ? "traveler" : "travelers"} · {money(result.budget_npr)} total budget
        </p>
        <div className="tags">
          {trip.interests.map((tag) => (
            <span key={tag}>{label(tag)}</span>
          ))}
        </div>
        {trip.preferences && <p className="memo">{trip.preferences}</p>}
        <div className="actions">
          <a className="link" href="#destinations">
            Change destination
          </a>
          <a className="link" href={"#destinations/" + result.destination_id}>
            Destination details
          </a>
          <a className="link" href="#home" onClick={reset}>
            Start over
          </a>
        </div>
      </section>
    </div>
  );
}
