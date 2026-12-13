import { useState } from "react";
import { ArrowUpRight, Sparkles } from "lucide-react";
import { label, type Rankings } from "./api";
import { Photo } from "./Destinations";

export function Recommendations({ rankings }: { rankings: Rankings }) {
  const [byTags, setByTags] = useState(!rankings.semantic);
  const matches = byTags ? rankings.baseline.filter((match) => match.overlap > 0) : rankings.semantic;
  return (
    <section className="picks" aria-labelledby="picks-title">
      <div className="section-head">
        <h2 id="picks-title">Recommended for you</h2>
        {rankings.semantic && (
          <div className="methods" role="group" aria-label="Ranking method">
            <button aria-pressed={!byTags} onClick={() => setByTags(false)}>
              <Sparkles /> AI match
            </button>
            <button aria-pressed={byTags} onClick={() => setByTags(true)}>
              Shared interests
            </button>
          </div>
        )}
      </div>
      {!rankings.semantic && (
        <p role="status">AI matching is offline. Results use your selected interests only.</p>
      )}
      <div aria-live="polite">
        <p>
          {byTags
            ? "Sorted by how many of your interests each destination shares."
            : "Based on your interests and any English note you added."}{" "}
          Travel time and total cost still need checking.
        </p>
        {!matches?.length ? (
          <p>No exact interest matches. Browse the full catalog below.</p>
        ) : (
          <ol className="picks-list">
            {matches.slice(0, 3).map((match, i) => (
              <li key={match.id}>
                <a className="pick panel" href={`#destinations/${match.id}`}>
                  <Photo id={match.id} />
                  <span className="rank">#{i + 1}</span>
                  <div>
                    <h3>
                      {match.name} <ArrowUpRight />
                    </h3>
                    {match.matched_interests.length > 0 && (
                      <div className="tags">
                        {match.matched_interests.map((tag) => (
                          <span key={tag}>{label(tag)}</span>
                        ))}
                      </div>
                    )}
                    <p>{match.examples.length ? match.examples.join(" · ") : match.description}</p>
                  </div>
                </a>
              </li>
            ))}
          </ol>
        )}
      </div>
      <h2>All destinations</h2>
    </section>
  );
}
