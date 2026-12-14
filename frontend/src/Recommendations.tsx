import { useState } from "react";
import { ArrowUpRight, SlidersHorizontal } from "lucide-react";
import { label, type Destination, type Match, type Rankings, type Result } from "./api";
import { amount, BudgetBadge } from "./Itinerary";
import { Photo } from "./Destinations";

type Props = {
  result: Result;
  rankings: Rankings;
  places?: Destination[];
  choose: (place: Match) => void;
  pending: boolean;
  error: string;
};

export function Recommendations({ result, rankings, places, choose, pending, error }: Props) {
  const [byTags, setByTags] = useState(!rankings.semantic);
  const [requested, setRequested] = useState<string>();
  const matches = (byTags ? rankings.baseline : rankings.semantic)?.filter(
    (match) => (!byTags || match.overlap > 0) && result.estimates?.[match.id]?.status !== "unavailable",
  );
  const group = result.party_size === 1 ? "1 traveler" : result.party_size + " travelers";
  const budget = result.budget_npr.toLocaleString("en-US");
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
          {rankings.semantic && (
            <div className="methods" role="group" aria-label="Ranking method">
              <button disabled={pending} aria-pressed={!byTags} onClick={() => setByTags(false)}>
                AI match
              </button>
              <button disabled={pending} aria-pressed={byTags} onClick={() => setByTags(true)}>
                Shared interests
              </button>
            </div>
          )}
          <a className="secondary" href="#plan" aria-label="Edit preferences">
            <SlidersHorizontal />
            Edit<span> preferences</span>
          </a>
        </div>
      </div>
      {!rankings.semantic && (
        <p role="status">AI matching is offline. Results use your selected interests only.</p>
      )}
      <div aria-live="polite" className="picks-list">
        {!matches?.length ? (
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
                      #{i + 1} {i === 0 && match.overlap ? "Best match" : "Match"}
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
                  <p>
                    {match.examples.length
                      ? "Local activities — " + match.examples.join(" · ")
                      : match.description}
                  </p>
                  {match.matched_interests.length > 0 && (
                    <div className="tags">
                      {match.matched_interests.map((tag) => (
                        <span key={tag}>{label(tag)}</span>
                      ))}
                    </div>
                  )}
                  <div className="pick-actions">
                    <div>
                      <small>
                        {estimate?.status === "incomplete" ? "Known costs" : "Round-trip estimate"} ·{" "}
                        {group}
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
        activities in the itinerary. Incomplete estimates exclude missing charges.
      </p>
      <h2>All destinations</h2>
    </section>
  );
}
