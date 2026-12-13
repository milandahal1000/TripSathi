import { useState } from "react";
import {
  BedDouble,
  Route,
  CalendarDays,
  ChevronDown,
  Footprints,
  Printer,
  Coffee,
  Utensils,
  MapPin,
} from "lucide-react";
import { label, type Amount, type Estimate, type Plan, type Result, type Stop, type Trip } from "./api";
import { Source } from "./Destinations";
import "./itinerary.css";

const icons = {
  transport: Route,
  stay: BedDouble,
  walk: Footprints,
  activity: MapPin,
  free: Coffee,
  meal: Utensils,
};

function time(value: string) {
  const [hour, minutes] = value.split(":");
  return (Number(hour) % 12 || 12) + ":" + minutes + (Number(hour) < 12 ? " AM" : " PM");
}

function Step({ event }: { event: Stop }) {
  const Icon = icons[event.kind];
  const start = event.leave_at ?? event.start;
  return (
    <li className="event">
      <time dateTime={start}>{time(start)}</time>
      <span className="marker">
        <Icon aria-hidden="true" />
      </span>
      <div>
        <h3>{event.name}</h3>
        {event.leave_at && (
          <p>
            {event.walk_minutes} min walk{event.back_at && " each way"} ·{" "}
            {event.visit_minutes
              ? event.visit_minutes + " min here"
              : "Tour starts at " +
                time(event.start) +
                (event.end ? " and ends at " + time(event.end) : "")}
            {event.back_at && " · Back at your hotel around " + time(event.back_at)}
          </p>
        )}
        {(event.note || event.kind === "transport") && (
          <p>
            {event.kind === "transport" && event.end && "Arrive around " + time(event.end) + ". "}
            {event.note}
          </p>
        )}
      </div>
    </li>
  );
}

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

function Breakdown({
  plan,
  result,
  changeEntry,
  pending,
  error,
}: Pick<Props, "plan" | "result" | "changeEntry" | "pending" | "error">) {
  const estimate = plan.summary;
  const partial = estimate.status === "incomplete";
  const [expanded, setExpanded] = useState(false);
  const group = result.party_size > 1;
  if (estimate.status === "unavailable") return null;
  const total = estimate.low === null ? "Prices to confirm" : amount(estimate);
  return (
    <aside className="breakdown panel">
      <div className="mobile-total">
        <div>
          <small>
            {partial ? "Incomplete estimate" : "Trip estimate"} · {result.party_size}{" "}
            {group ? "travelers" : "traveler"}
          </small>
          <strong>{total}</strong>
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
          Open each item to see prices for {result.party_size} {group ? "travelers" : "traveler"}.
        </p>
        {plan.entry_options.length > 0 && (
          <label className="admission">
            Entry fee for your group
            <select
              disabled={pending}
              value={result.entry_id ?? ""}
              onChange={(event) => changeEntry(event.target.value)}
            >
              <option value="">Mixed group or unsure</option>
              {plan.entry_options.map((o) => (
                <option value={o.id} key={o.id}>
                  {o.category}
                </option>
              ))}
            </select>
            <small>Choose a category only if everyone qualifies.</small>
            {error && (
              <span role="alert" className="risk">
                {error}
              </span>
            )}
          </label>
        )}
        {plan.charges.map((category) => (
          <details key={category.name} className="category">
            <summary>
              <span>
                <ChevronDown />
                {category.name}
              </span>
              <strong>
                {category.low === null ? "Check price" : amount(category)}
                {category.incomplete && category.low !== null && " + missing prices"}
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
            <span>
              {partial && estimate.low !== null ? "Known costs" : group ? "Group total" : "Trip total"}
            </span>
            <strong>{total}</strong>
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
          {partial && (
            <p className="risk" role="alert">
              We can’t tell if this trip fits your budget until you confirm the missing prices.
            </p>
          )}
        </div>
        {!partial && <p>These are estimates. Check prices before you book.</p>}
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
  return (
    <div className="wrap page itinerary">
      <div className="section-head">
        <div>
          <div className="meta">
            <span className="eyebrow">Suggested itinerary</span>
            <span>
              {result.days} {result.days === 1 ? "day" : "days"} · {result.party_size}{" "}
              {result.party_size === 1 ? "traveler" : "travelers"} · Nepal local time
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
          <Breakdown
            plan={plan}
            result={result}
            changeEntry={changeEntry}
            pending={pending}
            error={error}
          />
          <section className="timeline" aria-label="Day-by-day itinerary">
            {plan.days.map((day) => (
              <article key={day.day} className="panel day">
                <div className="day-head">
                  <span className="rank">Day {day.day}</span>
                  <h2>{day.title}</h2>
                  {day.low !== null && (
                    <small>
                      {day.incomplete ? "Known costs " : "Est. "}
                      {amount(day)}
                    </small>
                  )}
                </div>
                <ol className="steps">
                  {day.events.map((event) => (
                    <Step key={event.start} event={event} />
                  ))}
                </ol>
              </article>
            ))}
            <p>Times are approximate. Check departure times and opening hours before you go.</p>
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
