import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { ArrowLeft, ArrowRight, Check, CircleHelp, MapPin, Pencil, X } from "lucide-react";
import { api, label, useCatalog, type Destination, type Trip, type Result } from "./api";
import { DestinationPage, Gallery, Loading, Photo } from "./Destinations";
import { Recommendations } from "./Recommendations";
import { TripForm } from "./TripForm";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/lora";
import "@fontsource-variable/lora/wght-italic.css";
import "./style.css";

const initial: Trip = {
  origin: "Kathmandu",
  days: "3",
  party_size: "2",
  budget_npr: "",
  interests: [],
  preferences: "",
};

function Header({ browsing }: { browsing: boolean }) {
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <header>
      <div className="wrap bar">
        <a className="brand" href="#plan">
          <svg width="40" height="36" viewBox="0 0 43 38" aria-hidden="true">
            <circle cx="31" cy="8" r="6" fill="#df683c" />
            <path
              fill="currentColor"
              d="M0 33 17 4l10 17 5-8 11 20H20l-5-9-5 9Zm15-16 5 3 1-3-4-7-5 9Z"
              fillRule="evenodd"
            />
          </svg>
          TripSathi
        </a>
        <nav>
          <a href="#plan" aria-current={!browsing ? "page" : undefined}>
            Plan a trip
          </a>
          <a href="#destinations" aria-current={browsing ? "page" : undefined}>
            Destinations
          </a>
        </nav>
        <button className="help" onClick={() => dialog.current?.showModal()}>
          <CircleHelp />
          How it works
        </button>
      </div>
      <dialog ref={dialog} aria-labelledby="guide">
        <button className="close" aria-label="Close" onClick={() => dialog.current?.close()}>
          <X />
        </button>
        <h2 id="guide">How it works</h2>
        <ol>
          <li>
            Start in Kathmandu. Enter your trip length, number of travelers and budget for the whole
            group.
          </li>
          <li>
            Pick interests and add an optional English note for AI matches. You can also choose a
            destination first.
          </li>
          <li>
            Review the route and your trip details. Nothing is booked or saved, and rates may need
            confirmation.
          </li>
        </ol>
      </dialog>
    </header>
  );
}

function Summary({ result }: { result: Result }) {
  return (
    <p className="summary">
      {result.origin} · {result.days} {result.days === 1 ? "day" : "days"} · {result.party_size}{" "}
      {result.party_size === 1 ? "traveler" : "travelers"} · NPR{" "}
      {result.budget_npr.toLocaleString("en-US")} total budget
    </p>
  );
}

function Planner() {
  const [page, setPage] = useState(location.hash);
  const [trip, setTrip] = useState(initial);
  const [selected, setSelected] = useState<Destination>();
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const { data, ...catalog } = useCatalog<Destination[]>("destinations");
  const browsing = page.startsWith("#destinations");
  const detailId = page.slice("#destinations/".length);
  const main = useRef<HTMLElement>(null);

  useEffect(() => {
    function navigate() {
      setPage(location.hash);
      setError("");
    }
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);

  useLayoutEffect(() => {
    if (page) main.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [page]);

  function update(next: Trip) {
    setTrip(next);
    setError("");
    setResult(undefined);
  }

  async function submit(place?: Destination) {
    const from = location.hash;
    setPending(true);
    setError("");
    try {
      const checked = await api<Result>(place ? "trip-requests/validate" : "recommendations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...trip,
          days: Number(trip.days),
          party_size: Number(trip.party_size),
          budget_npr: Number(trip.budget_npr),
          destination_id: place?.id,
        }),
      });
      if (location.hash !== from) return;
      setSelected(place);
      setResult({ ...checked, rankings: checked.rankings ?? result?.rankings });
      location.hash = place ? "review" : "destinations";
    } catch (e) {
      if (location.hash === from) setError((e as Error).message);
    } finally {
      setPending(false);
    }
  }

  function choose(place: Destination) {
    if (result) void submit(place);
    else {
      setSelected(place);
      location.hash = "plan";
    }
  }

  return (
    <>
      <Header browsing={browsing} />
      <main ref={main} tabIndex={-1}>
        {browsing && detailId && !/^D[0-9]{2}$/.test(detailId) ? (
          <div className="wrap page">
            <p role="alert">Invalid destination link.</p>
            <a className="link" href="#destinations">
              Browse destinations
            </a>
          </div>
        ) : browsing && detailId ? (
          <DestinationPage key={detailId} id={detailId} choose={choose} error={error} pending={pending} />
        ) : browsing ? (
          <section className="wrap page">
            <a className="link" href="#plan">
              <ArrowLeft />
              {result ? "Edit trip" : "Plan a trip"}
            </a>
            <h1>{result ? "Choose your destination" : "Explore destinations"}</h1>
            {result && <Summary result={result} />}
            {result?.rankings && <Recommendations rankings={result.rankings} />}
            {data ? (
              <Gallery
                places={
                  result && !result.destination_id
                    ? data.filter((d) => result.available_ids.includes(d.id))
                    : data
                }
              />
            ) : (
              <Loading {...catalog} />
            )}
          </section>
        ) : page === "#review" && result?.destination_id ? (
          <div className="wrap page">
            <a className="link" href="#destinations">
              <ArrowLeft />
              Change destination
            </a>
            <section className="intro panel">
              <Photo id={result.destination_id} />
              <div>
                <span className="location">
                  <Check />
                  Trip request reviewed
                </span>
                <h1>{result.destination}</h1>
                <Summary result={result} />
                <div className="tags">
                  {trip.interests.map((tag) => (
                    <span key={tag}>{label(tag)}</span>
                  ))}
                </div>
                {trip.preferences && <p className="memo">{trip.preferences}</p>}
                {result.warning && (
                  <p role="alert" className="alert">
                    {result.warning}
                  </p>
                )}
                <p>
                  These are your trip preferences. Travel times and final costs still need confirmation.
                </p>
                <div className="actions">
                  <a className="primary" href="#plan">
                    <Pencil />
                    Edit trip
                  </a>
                  <a
                    className="link"
                    href="#plan"
                    onClick={() => {
                      update(initial);
                      setSelected(undefined);
                    }}
                  >
                    Start over
                  </a>
                </div>
              </div>
            </section>
          </div>
        ) : (
          <>
            <div className="hero">
              <div className="wrap">
                <h1>
                  Plan your <em>Nepal</em> trip
                </h1>
                <p>From Himalayan trails to jungle safaris, find your next adventure.</p>
                <span>
                  <MapPin />
                  Everest region
                </span>
              </div>
            </div>
            <div className="wrap">
              <TripForm
                trip={trip}
                update={update}
                selected={selected}
                pending={pending}
                error={error}
                clear={() => {
                  setSelected(undefined);
                  update(trip);
                }}
                submit={() => submit(selected)}
              />
              <section className="featured">
                <div className="section-head">
                  <h2>Explore destinations</h2>
                  <a className="link" href="#destinations">
                    View all <ArrowRight />
                  </a>
                </div>
                {data ? <Gallery places={data} home /> : <Loading {...catalog} />}
              </section>
            </div>
          </>
        )}
      </main>
      <footer className="wrap">
        <a href="/credits.html" target="_blank" rel="noopener">
          Photo credits
        </a>
        <a href="/status" target="_blank" rel="noopener">
          System status
        </a>
      </footer>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<Planner />);
