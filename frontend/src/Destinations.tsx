import { ArrowLeft, ArrowRight, ArrowUpRight, ChevronDown, MapPin, Search } from "lucide-react";
import { label, useCatalog, type Destination, type Details } from "./api";
import { NotFound } from "./NotFound";

export function Loading({ error, retry }: { error: string; retry: () => void }) {
  return error ? (
    <div className="alert" role="alert">
      {error}{" "}
      <button className="link" onClick={retry}>
        Try again
      </button>
    </div>
  ) : (
    <p role="status">Loading destinations…</p>
  );
}

const heroPhoto = "/photos/hero.jpg";

export function fallbackPhoto(id?: string) {
  return id && /^D(0[1-9]|10)$/.test(id) ? `/photos/${id}.jpg` : heroPhoto;
}

export function Photo({ id, uploaded, version }: { id: string; uploaded?: boolean; version?: string }) {
  const route = version ? "auth/admin/" : "";
  const fallback = fallbackPhoto(id);
  const src = uploaded
    ? `/api/${route}destinations/${id}/cover${version ? "?v=" + version : ""}`
    : fallback;
  const bundled = !uploaded && fallback !== heroPhoto;
  return (
    <img
      key={src}
      className="photo"
      srcSet={
        bundled ? `/photos/${id}-480.webp 480w, /photos/${id}-960.jpg 960w, ${src} 1920w` : undefined
      }
      sizes={bundled ? "auto, (max-width: 767px) 100vw, 500px" : undefined}
      src={src}
      alt=""
      loading="lazy"
      onError={(e) => {
        const image = e.currentTarget;
        const failed = image.currentSrc || image.src;
        if (failed.endsWith(heroPhoto)) return;
        image.removeAttribute("srcset");
        image.src = failed.endsWith(fallback) ? heroPhoto : fallback;
      }}
    />
  );
}

const featured = ["D03", "D02", "D01", "D05"];

type GalleryProps = { places: Destination[] } & (
  | { home: true }
  | { home?: false; query: string; setQuery: (value: string) => void }
);

export function Gallery(props: GalleryProps) {
  const { places, home } = props;
  const visible = home
    ? [
        ...featured.flatMap((id) => places.filter((place) => place.id === id)),
        ...places.filter((place) => !featured.includes(place.id)),
      ].slice(0, featured.length)
    : places.filter((place) =>
        [place.name, place.district, ...place.tags.map(label)]
          .join(" ")
          .toLowerCase()
          .includes(props.query.trim().toLowerCase()),
      );
  return (
    <>
      {!home && (
        <label className="search control">
          <Search />
          <input
            aria-label="Search destinations"
            type="search"
            value={props.query}
            placeholder="Search by place or interest"
            onChange={(event) => props.setQuery(event.target.value)}
          />
        </label>
      )}
      {!places.length || (home && !visible.length) ? (
        <p role="status">No destinations are available right now.</p>
      ) : !home && !visible.length ? (
        <p role="status">
          No matching destinations.{" "}
          <button className="link" onClick={() => props.setQuery("")}>
            Clear search
          </button>
        </p>
      ) : (
        <div className="cards">
          {visible.map((place) => (
            <a key={place.id} href={`#destinations/${place.id}`} className="card panel">
              <Photo id={place.id} uploaded={place.has_cover} />
              <div>
                <div className="card-head">
                  <h3>{home ? place.name.split(" · ")[0] : place.name}</h3>
                  <small>{place.district}</small>
                </div>
                <p>{place.description.split(/(?<=\.) /)[0]}</p>
                <span className="compact">{place.tags.slice(0, 2).map(label).join(" · ")}</span>
                <span className="card-link">
                  View details <ArrowRight />
                </span>
              </div>
            </a>
          ))}
        </div>
      )}
    </>
  );
}

export function Source({ url }: { url: string }) {
  if (!/^https?:\/\/[^/?#]/i.test(url) || /[\s\\\x00-\x1f\x7f]/.test(url) || !URL.canParse(url)) {
    return null;
  }
  const source = new URL(url);
  if (source.username || source.password || source.port === "0") return null;
  return (
    <a className="link" href={source.href} target="_blank" rel="noopener noreferrer">
      Source <ArrowUpRight />
    </a>
  );
}

function priceOf(option: Details["activities"][number]) {
  const { low, high, charge_unit, evidence } = option;
  if (low === null) return "Quote needed";
  const from = high === null || /from/i.test(charge_unit) || /from/i.test(evidence);
  const range = high !== null && high > low ? "–" + high.toLocaleString("en-US") : "";
  return `${from ? "From " : ""}NPR ${low.toLocaleString("en-US")}${range}`;
}

const sections = [
  ["activities", "Activities & admission"],
  ["transport", "Getting there"],
  ["stays_and_meals", "Stays, meals & guides"],
] as const;

export function DestinationPage({
  id,
  choose,
  pending,
  error,
}: {
  id: string;
  choose: (place: Destination) => void;
  pending: boolean;
  error: string;
}) {
  const { data: place, ...state } = useCatalog<Details>("destinations/" + id);
  if (state.notFound) return <NotFound />;
  return (
    <div className="wrap page">
      <a className="link" href="#destinations">
        <ArrowLeft />
        All destinations
      </a>
      {!place ? (
        <Loading {...state} />
      ) : (
        <>
          <div className="intro panel">
            <Photo id={id} uploaded={place.has_cover} />
            <div>
              <span className="location">
                <MapPin />
                {place.district} district
              </span>
              <h1>{place.name}</h1>
              <p>
                {place.description} <Source url={place.source_url} />
              </p>
              <p>{place.access}</p>
              <div className="tags">
                {place.tags.map((tag) => (
                  <span key={tag}>{label(tag)}</span>
                ))}
              </div>
              {place.planning_available ? (
                <button className="primary" disabled={pending} onClick={() => choose(place)}>
                  {pending ? "Checking route…" : "Choose this destination"}
                  <ArrowRight />
                </button>
              ) : (
                <p className="planning-note">
                  <strong>Trip planning isn’t available yet.</strong>{" "}
                  {place.planning_note || "We’re still confirming routes and prices."}
                </p>
              )}
              {error && (
                <p className="alert" role="alert">
                  {error}
                </p>
              )}
            </div>
          </div>
          {(place.nearby_places.length > 0 || sections.some(([key]) => place[key].length)) && (
            <div className="facts">
              <section>
                <h2>Travel costs</h2>
                <p>Rates are per listed unit. Confirm prices and availability before traveling.</p>
                {sections.map(([key, title]) => (
                  <details className="panel" key={key}>
                    <summary>
                      {title} <ChevronDown />
                    </summary>
                    {!place[key].length && <p>No records available.</p>}
                    {place[key].map((option) => (
                      <article key={option.id}>
                        <h3>{option.route ? `${option.route} · ${option.mode}` : option.name}</h3>
                        <strong>{priceOf(option)}</strong> · {option.charge_unit}
                        {option.simulation && (
                          <div className="simulation-note">
                            <strong>Simulated estimate</strong>
                            <p>
                              NPR {option.simulation.low.toLocaleString("en-US")}–
                              {option.simulation.high.toLocaleString("en-US")} · {option.simulation.unit}
                              {option.simulation.capacity &&
                                " · " + option.simulation.capacity + " people each"}
                            </p>
                            <p>
                              {option.simulation.rate_assumed
                                ? ["A24", "A29"].includes(option.id)
                                  ? "Allowance for incidental expenses"
                                  : "Planning allowance"
                                : "Catalog price with assumed capacity"}
                              . Confirm before booking.
                            </p>
                          </div>
                        )}
                        <p>
                          {[
                            option.visitor_category,
                            option.travel_time,
                            option.minutes && `${option.minutes} min`,
                            option.evidence,
                          ]
                            .filter(Boolean)
                            .join(" · ")}
                        </p>
                        <p>{option.notes}</p>
                        <small>
                          {option.simulation?.rate_assumed ? "Catalog reference only · " : ""}Checked{" "}
                          {option.checked_on} · <Source url={option.source_url} />
                        </small>
                      </article>
                    ))}
                  </details>
                ))}
              </section>
              <section>
                <h2>Nearby places</h2>
                {!place.nearby_places.length && <p>No nearby places listed.</p>}
                {place.nearby_places.map((p) => (
                  <article key={p.id}>
                    <h3>{p.name}</h3>
                    <p>
                      {p.access} · {p.travel_or_visit_time || "Timing unconfirmed"}{" "}
                      <Source url={p.source_url} />
                    </p>
                  </article>
                ))}
              </section>
            </div>
          )}
        </>
      )}
    </div>
  );
}
