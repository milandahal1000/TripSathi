import { useState } from "react";
import { ArrowUpRight, CalendarDays, CircleCheck, SlidersHorizontal } from "lucide-react";
import {
  label,
  type Destination,
  type Estimate,
  type HybridMatch,
  type Match,
  type Rankings,
  type Result,
} from "./api";
import { amount, BudgetBadge, money, SimulationNote } from "./Itinerary";
import { Photo } from "./Destinations";

type Props = {
  result: Result;
  rankings: Rankings;
  places?: Destination[];
  choose: (place: Match) => void;
  preferences: string;
  tryDays: (days: number) => void;
  pending: boolean;
  error: string;
};

const methods = [
  ["hybrid", "Best Match"],
  ["semantic", "AI Match"],
  ["baseline", "Shared Interests"],
] as const;

function Evidence({ match, days }: { match: HybridMatch; days: number }) {
  const free = days - match.scheduled_days;
  const interests = [...new Set([...match.matched_interests, ...match.activity_interests])];
  return (
    <div className="evidence">
      {interests.length > 0 ? (
        <p>
          <CircleCheck /> Matches {interests.map(label).join(" · ")}
        </p>
      ) : (
        <p>{match.description}</p>
      )}
      <p>
        <CalendarDays />
        {days}-day itinerary{free > 0 && ` · ${free} free ${free === 1 ? "day" : "days"}`}
      </p>
      {match.scheduled_activities.map((visit) => (
        <p key={visit}>
          <CircleCheck /> {visit}
        </p>
      ))}
    </div>
  );
}

function BudgetNote({ estimate, match }: { estimate: Estimate; match: HybridMatch }) {
  if (estimate.status === "unavailable") return null;
  return (
    <div className="budget-note">
      {estimate.remaining !== null && <p>{money(estimate.remaining)} left at the upper estimate.</p>}
      {!estimate.simulated && match.missing_categories.length > 0 && (
        <p className="risk">
          Confirm prices for{" "}
          {new Intl.ListFormat("en").format(match.missing_categories.map((name) => name.toLowerCase()))}.
        </p>
      )}
      {estimate.shortfall > 0 && (
        <p className="risk">
          {estimate.simulated ? "Simulated minimum is " : "At least "}
          {money(estimate.shortfall)} over budget.
        </p>
      )}
      {estimate.possible_overrun !== null && (
        <p className="risk">
          {estimate.simulated
            ? "Simulated costs may exceed"
            : estimate.status === "incomplete"
              ? "Known costs alone may exceed"
              : "The upper estimate exceeds"}{" "}
          your budget by {money(estimate.possible_overrun)}.
        </p>
      )}
    </div>
  );
}

function sharesInterest(match: Match | HybridMatch) {
  return match.matched_interests.length > 0 ||
    ("activity_interests" in match && match.activity_interests.length > 0);
}

export function Recommendations({
  result, rankings, places, choose, preferences, tryDays, pending, error,
}: Props) {
  const available = methods.filter(([key]) => rankings[key] != null);
  const [selected, setSelected] = useState<keyof Rankings>(available[0][0]);
  const method = rankings[selected] ? selected : available[0][0];
  const [requested, setRequested] = useState<string>();
  const rows: (Match | HybridMatch)[] = rankings[method] ?? [];
  const matches = rows.filter(
    (match) =>
      (method !== "baseline" || match.overlap > 0) &&
      result.estimates?.[match.id]?.status !== "unavailable",
  );
  const group = result.party_size === 1 ? "1 traveler" : result.party_size + " travelers";
  const budget = result.budget_npr.toLocaleString("en-US");
  const noDirect = !matches.some(sharesInterest);
  const words = new Set(preferences.toLowerCase().split(/\P{L}+/u));
  const excluded = rankings.baseline.flatMap((match) => {
    const estimate = result.estimates?.[match.id];
    if (estimate?.status !== "unavailable") return [];
    const named = words.has(match.name.toLowerCase().split(" ")[0]);
    if (!named && (!noDirect || !sharesInterest(match))) return [];
    return [{ ...match, named, reason: estimate.reason, days: estimate.minimum_days }];
  });
  const suggestions = excluded.some((item) => item.named)
    ? excluded.filter((item) => item.named)
    : excluded.slice(0, 2);
  return (
    <section className="picks" aria-label="Destination recommendations">
      <div className="section-head">
        <div>
          <h1>Recommended destinations</h1>
          <p>
            From {result.origin} · {result.days} {result.days === 1 ? "day" : "days"} · {group} · Budget
            NPR {budget}
          </p>
        </div>
        <div className="tools">
          {available.length > 1 && (
            <div className="methods" role="group" aria-label="Ranking method">
              {available.map(([key, title]) => (
                <button
                  key={key}
                  disabled={pending}
                  aria-pressed={method === key}
                  onClick={() => setSelected(key)}
                >
                  {title}
                </button>
              ))}
            </div>
          )}
          <a className="secondary" href="#plan" aria-label="Edit preferences">
            <SlidersHorizontal />
            Edit<span> preferences</span>
          </a>
        </div>
      </div>
      {!rankings.semantic && (
        <p role="status">AI matching is offline. Your preference note won't affect these results.</p>
      )}
      <p className="method-note">
        {method === "hybrid"
          ? "Best Match weighs your interests, scheduled visits and trip length alongside your budget and any missing prices."
          : method === "semantic"
            ? "AI Match compares your interests and note with each destination’s description, tags and activities."
            : "Shared Interests ranks places by the number of interests you have in common."}
      </p>
      {(noDirect || suggestions.length > 0) && (
        <div className="schedule-note" role="status">
          {noDirect && (
            <p><strong>No direct match for your interests in {result.days} {result.days === 1 ? "day" : "days"}.</strong></p>
          )}
          {suggestions.map(({ id, name, reason, days }) => (
            <div key={id}>
              <p><strong>{name}</strong> · {reason}</p>
              {days && (
                <button
                  className="secondary"
                  disabled={pending}
                  onClick={() => {
                    setRequested(undefined);
                    tryDays(days);
                  }}
                >
                  Try {days} days
                </button>
              )}
            </div>
          ))}
        </div>
      )}
      {error && !requested && <p className="alert" role="alert">{error}</p>}
      <div aria-live="polite" className="picks-list">
        {!matches.length ? (
          <p>
            No matching schedules for these preferences. Try more days or browse the full catalog below.
          </p>
        ) : (
          matches.slice(0, 3).map((match, i) => {
            const estimate = result.estimates?.[match.id];
            const destination = places?.find((p) => p.id === match.id);
            return (
              <article key={match.id} className="pick panel">
                <Photo id={match.id} uploaded={destination?.has_cover} />
                <div className="pick-body">
                  <div className="pick-top">
                    <span className="rank">
                      #{i + 1} {!sharesInterest(match) && (method === "hybrid" || noDirect)
                        ? "Alternative"
                        : i === 0 && method === "hybrid" ? "Best match" : "Match"}
                    </span>
                    {destination && (
                      <span className="district">{destination.district} district · Nepal</span>
                    )}
                    {estimate && <BudgetBadge estimate={estimate} />}
                  </div>
                  <h2>
                    <a href={`#destinations/${match.id}`}>
                      {match.name} <ArrowUpRight />
                    </a>
                  </h2>
                  {"score" in match ? (
                    <>
                      <Evidence match={match} days={result.days} />
                      {estimate && <BudgetNote match={match} estimate={estimate} />}
                    </>
                  ) : (
                    <p>
                      {match.examples.length
                        ? "Local activities — " + match.examples.join(" · ")
                        : match.description}
                    </p>
                  )}
                  {!("score" in match) && match.matched_interests.length > 0 && (
                    <div className="tags">
                      {match.matched_interests.map((tag) => (
                        <span key={tag}>{label(tag)}</span>
                      ))}
                    </div>
                  )}
                  {estimate && <SimulationNote estimate={estimate} />}
                  <div className="pick-actions">
                    <div>
                      <small>
                        {estimate?.simulated
                          ? estimate.unresolved?.length
                            ? "Simulated subtotal"
                            : "Simulated total"
                          : estimate?.status === "incomplete"
                            ? "Known costs"
                            : "Round-trip estimate"}{" "}
                        · {group}
                      </small>
                      <strong>{estimate ? amount(estimate) : "Check rates"}</strong>
                    </div>
                    <button
                      className={i === 0 ? "primary" : "secondary"}
                      disabled={pending}
                      onClick={() => {
                        setRequested(match.id);
                        choose(match);
                      }}
                    >
                      {pending && requested === match.id ? "Checking route…" : "Plan this trip"}
                    </button>
                  </div>
                  {error && requested === match.id && (
                    <p className="alert" role="alert">
                      {error}
                    </p>
                  )}
                </div>
              </article>
            );
          })
        )}
      </div>
      <p>
        Picks have a schedule for your trip length. Estimates cover the whole party and only the
        activities in the itinerary. Missing charges are excluded. Best Match gives simulated costs less
        weight.
      </p>
      <h2>All destinations</h2>
    </section>
  );
}
