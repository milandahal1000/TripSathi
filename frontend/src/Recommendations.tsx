import { useState } from "react";
import { ArrowUpRight, CircleCheck, SlidersHorizontal } from "lucide-react";
import { label, type Destination, type Match, type Rankings, type Result } from "./api";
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
  const matches = byTags ? rankings.baseline.filter((match) => match.overlap > 0) : rankings.semantic;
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
          <p>No exact interest matches. Browse the full catalog below.</p>
        ) : (
          matches.slice(0, 3).map((match, i) => {
            const district = places?.find((p) => p.id === match.id)?.district;
            return (
              <article key={match.id} className="pick panel">
                <Photo id={match.id} />
                <div className="pick-body">
                  <div className="pick-top">
                    <span className="rank">
                      #{i + 1} {i === 0 ? "Best match" : "Match"}
                    </span>
                    {district && <span className="district">{district} district · Nepal</span>}
                    {match.overlap > 0 && (
                      <span className="overlap">
                        <CircleCheck />
                        {match.overlap} shared {match.overlap === 1 ? "interest" : "interests"}
                      </span>
                    )}
                  </div>
                  <h2>
                    <a href={`#destinations/${match.id}`}>
                      {match.name} <ArrowUpRight />
                    </a>
                  </h2>
                  <p>
                    {match.examples.length
                      ? "Activities for you — " + match.examples.join(" · ")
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
                      <small>Budget for {group}</small>
                      <strong>NPR {budget}</strong>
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
        Travel times and total costs still need confirmation. Open a destination to see individual rates.
      </p>
      <h2>All destinations</h2>
    </section>
  );
}
