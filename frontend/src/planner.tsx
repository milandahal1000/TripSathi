import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { ArrowLeft, ArrowRight, Check, Compass, Pencil } from "lucide-react";
import { api, label, useCatalog, type Destination, type Trip, type Result } from "./api";
import { DestinationPage, Gallery, Loading, Photo } from "./Destinations";
import { Recommendations } from "./Recommendations";
import { TripForm } from "./TripForm";
import { Layout } from "./Layout";

const initial: Trip = {
  origin: "Kathmandu",
  days: "3",
  party_size: "2",
  budget_npr: "",
  interests: [],
  preferences: "",
};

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
  const [selected, setSelected] = useState<Pick<Destination, "id" | "name">>();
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

  async function submit(place?: Pick<Destination, "id" | "name">) {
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
    <Layout planning={page === "#plan" || page === "#review"}>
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
            {result?.rankings ? (
              <Recommendations
                result={result}
                rankings={result.rankings}
                places={data}
                pending={pending}
                error={error}
                choose={submit}
              />
            ) : (
              <>
                <a className="link" href="#plan">
                  <ArrowLeft />
                  {result ? "Edit trip" : "Plan a trip"}
                </a>
                <h1>Explore destinations</h1>
                {result && <Summary result={result} />}
              </>
            )}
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
                    href="#home"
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
        ) : page === "#plan" ? (
          <div className="wrap page preferences">
            <h1>Tell us about your trip</h1>
            <p>
              Enter your starting city, days and NPR budget{" "}
              {selected
                ? "to review your trip to " + selected.name + "."
                : "to see ranked destinations across Nepal."}
            </p>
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
          </div>
        ) : (
          <div className="wrap page home">
            <section className="hero">
              <div>
                <span className="eyebrow">
                  <Compass />
                  Nepal travel planner
                </span>
                <h1>Plan your next trip in Nepal.</h1>
                <p>
                  Find places that match your interests and compare travel prices in NPR.{" "}
                  <span className="desktop">
                    Explore activities, transport and stays for your trip from Kathmandu.
                  </span>
                </p>
                <div className="actions">
                  <a className="primary" href="#destinations">
                    Find destinations
                  </a>
                  <a className="secondary" href="#plan">
                    Plan a trip
                  </a>
                </div>
              </div>
              <img
                src="/photos/hero.jpg"
                alt="Sunrise over terraced hills and Himalayan peaks in Nepal"
                fetchPriority="high"
              />
            </section>
            <section>
              <div className="section-head">
                <div>
                  <h2>Popular places to start</h2>
                  <p>Explore lakes, jungle plains, mountain ridges and sacred gardens.</p>
                </div>
                <a className="link" href={result?.rankings ? "#destinations" : "#plan"}>
                  See ranked matches <ArrowRight />
                </a>
              </div>
              {data ? <Gallery places={data} home /> : <Loading {...catalog} />}
            </section>
          </div>
        )}
      </main>
    </Layout>
  );
}

createRoot(document.getElementById("root")!).render(<Planner />);
