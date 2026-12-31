import { useContext, useState } from "react";
import {
  BedDouble,
  Bookmark,
  BookmarkCheck,
  Route,
  MapPinPlus,
  CalendarDays,
  ChevronDown,
  Footprints,
  Printer,
  Trash2,
  Coffee,
  Utensils,
  MapPin,
} from "lucide-react";
import {
  label,
  postAuth,
  useCatalog,
  type Alternative,
  type TripChanges,
  type Amount,
  type Estimate,
  type Plan,
  type Result,
  type Stop,
  type Trip,
} from "./api";
import { TripAccount } from "./TripAccount";
import { Source } from "./Destinations";
import { NotFound } from "./NotFound";
import { planRequest } from "./planRequest";
import { useSavedTrips } from "./useSavedTrips";
import "./itinerary.css";

const icons = {
  transport: Route,
  stay: BedDouble,
  walk: Footprints,
  activity: MapPin,
  free: Coffee,
  meal: Utensils,
};

export function time(value: string) {
  const [hour, minutes] = value.split(":");
  return (Number(hour) % 12 || 12) + ":" + minutes + (Number(hour) < 12 ? " AM" : " PM");
}

export function Step({ event }: { event: Stop }) {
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
            {event.back_at && " · Back around " + time(event.back_at)}
          </p>
        )}
        {(event.note || event.kind === "transport") && (
          <p>
            {event.kind === "transport" && event.end && "Arrive around " + time(event.end) + ". "}
            {event.kind === "activity" &&
              event.source_url &&
              event.end &&
              "Allow until " + time(event.end) + ". "}
            {event.note}
          </p>
        )}
        {event.source_url && (
          <small>
            Route timing · <Source url={event.source_url} />
          </small>
        )}
        {event.permit_url && (
          <small>
            {" "}
            Trek permits · <Source url={event.permit_url} />
          </small>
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
  if (estimate.simulated) return <span className="budget-badge simulated">Simulated estimate</span>;
  return <span className={"budget-badge " + estimate.status}>{labels[estimate.status]}</span>;
}

export function SimulationNote({ estimate }: { estimate: Estimate }) {
  if (!estimate.simulated) return null;
  return (
    <div className="simulation-note">
      <strong>Includes simulated costs</strong>
      <p>Some prices or capacities are assumptions. Confirm rates before booking.</p>
      {!!estimate.unresolved?.length && <p>Still missing · {estimate.unresolved.join(" · ")}</p>}
    </div>
  );
}

function Breakdown({
  plan,
  result,
  changeEntry,
  pending,
  error,
}: Pick<Props, "plan" | "result"> & Partial<Pick<Props, "changeEntry" | "pending" | "error">>) {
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
            {estimate.simulated
              ? "Simulated estimate"
              : partial
                ? "Incomplete estimate"
                : "Trip estimate"}{" "}
            · {result.party_size} {group ? "travelers" : "traveler"}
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
        <SimulationNote estimate={estimate} />
        {changeEntry && plan.entry_options.length > 0 && (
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
                {category.simulated && <small>Simulated</small>}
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
                      {line.simulation?.capacity_assumed && " (assumed)"}
                    </small>
                  </>
                )}
                <div>
                  {line.evidence} {line.checked_on && " · Checked " + line.checked_on}{" "}
                  {line.source_url && <Source url={line.source_url} />}
                  {line.simulation && !line.simulation.rate_assumed && " · Simulated capacity"}
                </div>
              </div>
            ))}
          </details>
        ))}
        <div className="totals" aria-live="polite">
          {estimate.catalog_subtotal && (
            <div className="cost-row">
              <span>Catalog subtotal</span>
              <b>
                {estimate.catalog_subtotal.low === null
                  ? "No priced items"
                  : amount(estimate.catalog_subtotal)}
              </b>
            </div>
          )}
          <div className="cost-row">
            <span>
              {estimate.simulated
                ? estimate.unresolved?.length
                  ? "Simulated subtotal"
                  : "Simulated total"
                : partial && estimate.low !== null
                  ? "Known costs"
                  : group
                    ? "Group total"
                    : "Trip total"}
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
              <span>{estimate.simulated ? "Simulated minimum overrun" : "Short by at least"}</span>
              <b>{money(estimate.shortfall)}</b>
            </div>
          )}
          {estimate.possible_overrun !== null && (
            <div className="cost-row risk">
              <span>Possible overrun</span>
              <b>{money(estimate.possible_overrun)}</b>
            </div>
          )}
          {partial && !estimate.simulated && (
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
  transportError: string;
  switchTransport: () => void;
  revise: (changes: TripChanges) => void;
  alternative: (place: Alternative) => void;
  reset: () => void;
};

function AddedStops({
  plan,
  result,
  pending,
  revise,
}: Pick<Props, "plan" | "result" | "pending" | "revise">) {
  if (!plan.changes?.length) return null;
  return (
    <section className="added-stops panel" aria-label="Added stops">
      <h2>Added stops</h2>
      {plan.changes.map(({ place_id, day }) => {
        const place = plan.nearby?.find((p) => p.id === place_id);
        const stop = result.stops?.find((s) => s.place_id === place_id);
        if (!place || !stop) return null;
        const { without } = place;
        return (
          <div className="added-stop" key={place_id}>
            <div>
              <strong>
                Day {day} · {place.name}
              </strong>
              {without && (
                <p>
                  Without this stop · {without.days} {without.days === 1 ? "day" : "days"} ·{" "}
                  {without.summary.status === "incomplete" && "Known costs "}
                  {amount(without.summary)}
                </p>
              )}
              {stop.action === "replace" && <p>Removing it restores the original visit.</p>}
              {without && without.days > result.days && (
                <p className="risk">Keeping your other stops will require an extra day.</p>
              )}
            </div>
            <button
              className="secondary"
              disabled={pending}
              aria-label={"Remove " + place.name}
              onClick={() =>
                revise({
                  days: without?.days ?? result.days - Number(stop.action === "extend"),
                  stops: without?.stops ?? result.stops?.filter((s) => s.place_id !== place_id),
                })
              }
            >
              <Trash2 /> Remove
            </button>
          </div>
        );
      })}
    </section>
  );
}

function Savings({
  plan,
  result,
  revise,
  alternative,
  pending,
}: Pick<Props, "plan" | "result" | "revise" | "alternative" | "pending">) {
  const help = plan.budget_help;
  if (!help) return null;
  const { cheaper, alternatives } = help;
  const best = cheaper?.summary ?? plan.summary;
  if (best.status === "unavailable") return null;
  const destination = result.destination?.split(" · ")[0];
  return (
    <section className="panel savings" aria-label="Budget options">
      <h2>Ways to lower your cost</h2>
      {cheaper ? (
        <>
          <h3>
            1. Keep {destination} and save {money(cheaper.saving)}
          </h3>
          <p>
            Take the {time(cheaper.out)} bus from Kathmandu and the {time(cheaper.back)} bus back. Keep
            your visits and overnight stays.
          </p>
          <div className="cost-row">
            <strong>
              {best.status === "incomplete" && "Known costs "}
              {amount(best)}
            </strong>
            <BudgetBadge estimate={best} />
          </div>
          <button
            className="primary"
            disabled={pending}
            onClick={() => revise({ outbound: "default", early_buses: true })}
          >
            Apply cheaper plan
          </button>
        </>
      ) : (
        <p>
          {result.early_buses
            ? "You’re already using the lower-cost buses."
            : "We couldn’t verify a cheaper option for " + destination + "."}
        </p>
      )}
      {best.status !== "within" && (
        <>
          <p className="risk">
            {best.shortfall > 0
              ? (best.simulated ? "The simulated minimum is " : "Still at least ") +
                money(best.shortfall) +
                " over budget."
              : best.possible_overrun !== null
                ? (best.simulated ? "The simulated upper estimate" : "The upper estimate") +
                  " exceeds your budget by " +
                  money(best.possible_overrun) +
                  "."
                : "The known costs fit. Confirm the missing prices before you decide."}
          </p>
          {alternatives.length ? (
            <>
              <h3>{cheaper && "2. "}Other trips within your budget</h3>
              <p>Same trip length and group size. Switching starts a new itinerary.</p>
              {alternatives.map((place) => (
                <div className="cost-row alternative" key={place.id}>
                  <div>
                    <strong>{place.name}</strong>
                    <p>{amount(place.summary)}</p>
                    <small>
                      {place.shared.length ? place.shared.map(label).join(" · ") : "No shared interests"}
                    </small>
                  </div>
                  <button className="secondary" disabled={pending} onClick={() => alternative(place)}>
                    Switch to {place.name.split(" · ")[0]}
                  </button>
                </div>
              ))}
            </>
          ) : (
            <p>No other fully priced trip fits your budget for this length and group size.</p>
          )}
        </>
      )}
    </section>
  );
}

function revealTransportError(node: HTMLParagraphElement | null) {
  node?.scrollIntoView({ block: "nearest" });
}

export function Itinerary({
  result,
  plan,
  trip,
  previous,
  pending,
  error,
  transportError,
  switchTransport,
  revise,
  alternative,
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
        <div className="actions">
          {!blocked && result.version && (
            <SaveTrip key={result.version} result={result} pending={pending} />
          )}
          {Boolean(plan.nearby?.length) && (
            <a className="secondary" href="#nearby">
              <MapPinPlus /> Nearby stops
            </a>
          )}
          <a className="secondary" href="#plan">
            <CalendarDays /> Edit trip
          </a>
        </div>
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
            {error && !plan.entry_options.length && (
              <p className="alert" role="alert">
                {error}
              </p>
            )}
            <AddedStops plan={plan} result={result} pending={pending} revise={revise} />
            <Savings
              plan={plan}
              result={result}
              pending={pending}
              revise={revise}
              alternative={alternative}
            />
            <Schedule plan={plan} />
            {plan.can_switch && (
              <div className="transport-choice">
                <button className="secondary" disabled={pending} onClick={switchTransport}>
                  {pending ? "Updating…" : plan.car ? "Use outbound bus" : "Use private car outbound"}
                </button>
                <small>Return by bus in either case.</small>
                {transportError && (
                  <p className="alert" role="alert" ref={revealTransportError}>
                    {transportError}{" "}
                    <button className="link" onClick={switchTransport}>Try again</button>
                  </p>
                )}
              </div>
            )}
            {result.early_buses && (
              <button className="link" disabled={pending} onClick={() => revise({ early_buses: false })}>
                Use the original buses
              </button>
            )}
            {previous?.plan && previous.plan.summary.low != null && (
              <p role="status">
                Previous{" "}
                {previous.plan.summary.simulated
                  ? "simulated estimate"
                  : previous.plan.summary.status === "incomplete"
                    ? "known costs"
                    : "estimate"}{" "}
                ·{" "}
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

function Schedule({ plan }: { plan: Plan }) {
  return (
    <>
      {plan.days.map((day) => (
        <article key={day.day} className="panel day">
          <div className="day-head">
            <span className="rank">Day {day.day}</span>
            <h2>{day.title}</h2>
            {day.low !== null && (
              <small>
                {day.simulated ? "Simulated " : day.incomplete ? "Known costs " : "Est. "}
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
    </>
  );
}

function SaveTrip({ result, pending }: Pick<Props, "result" | "pending">) {
  const { email, signIn } = useContext(TripAccount);
  const { data, error, changed } = useSavedTrips();
  const [saving, setSaving] = useState(false);
  const [failure, setFailure] = useState("");

  async function save() {
    setSaving(true);
    setFailure("");
    try {
      await postAuth("trips/" + result.version, planRequest(result));
      changed();
    } catch (e) {
      setFailure((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return data?.some((item) => item.version === result.version) ? (
    <span role="status" className="trip-saved">
      <BookmarkCheck /> Saved{" "}
      <a href="#saved" className="link">
        View saved trips
      </a>
    </span>
  ) : (
    <>
      <button
        className="primary"
        disabled={pending || saving || email === undefined || (!!email && !data && !error)}
        onClick={() => (email ? save() : signIn(save))}
      >
        <Bookmark /> {saving ? "Saving…" : "Save plan"}
      </button>
      {failure && (
        <p className="risk" role="alert">
          {failure}
        </p>
      )}
    </>
  );
}

export function SavedItinerary({ version }: { version: string }) {
  const { email, signIn } = useContext(TripAccount);
  if (!/^[a-f0-9]{64}$/.test(version)) return <NotFound saved />;
  if (email === undefined)
    return (
      <p className="wrap page" role="status">
        Checking your account…
      </p>
    );
  if (!email)
    return (
      <div className="wrap page">
        <button className="primary" onClick={() => signIn()}>
          Sign in to view your saved trip
        </button>
      </div>
    );
  return <TripSnapshot key={email + version} version={version} />;
}

function TripSnapshot({ version }: { version: string }) {
  const { data, error, retry, notFound } = useCatalog<Result & { saved_at: string; plan: Plan }>(
    "auth/trips/" + version,
  );
  if (notFound) return <NotFound saved />;
  if (error)
    return (
      <div className="wrap page">
        <p role="alert">{error}</p>
        <div className="actions">
          <button className="link" onClick={retry}>
            Try again
          </button>
          <a className="link" href="#saved">
            Back to saved trips
          </a>
        </div>
      </div>
    );
  if (!data)
    return (
      <p className="wrap page" role="status">
        Loading saved trip…
      </p>
    );
  return (
    <div className="wrap page itinerary">
      <div className="section-head">
        <div>
          <div className="meta">
            <span className="eyebrow">
              <BookmarkCheck /> Saved {new Date(data.saved_at).toLocaleDateString()}
            </span>
            {data.days} {data.days === 1 ? "day" : "days"} · {data.party_size}{" "}
            {data.party_size === 1 ? "traveler" : "travelers"}
          </div>
          <h1>
            {data.origin} to {data.destination?.split(" · ")[0]} itinerary
          </h1>
          <p>Prices and times reflect the day you saved this trip. Check them before traveling.</p>
        </div>
        <a className="secondary" href="#saved">
          <Bookmark /> Back to saved trips
        </a>
      </div>
      <div className="plan-grid">
        <Breakdown plan={data.plan} result={data} />
        <section className="timeline" aria-label="Day-by-day itinerary">
          <Schedule plan={data.plan} />
        </section>
      </div>
    </div>
  );
}
