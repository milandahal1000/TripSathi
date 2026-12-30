import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { ArrowLeft, ArrowRight, Compass } from "lucide-react";
import { api, useCatalog, type Destination, type Trip, type TripChanges, type Result } from "./api";
import { Layout } from "./Layout";
import { DestinationPage, Gallery, Loading } from "./Destinations";
import { Recommendations } from "./Recommendations";
import { TripForm } from "./TripForm";
import { Itinerary, SavedItinerary } from "./Itinerary";
import { SavedTrips } from "./SavedTrips";
import { Revisions } from "./Revisions";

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

function currentOptions(result: Result): TripChanges {
  return {
    stops: result.stops,
    early_buses: result.early_buses,
    outbound: result.plan?.car ? "private_car" : "default",
    entry_id: result.entry_id,
  };
}

function Planner() {
  const [page, setPage] = useState(location.hash);
  const [trip, setTrip] = useState(initial);
  const [selected, setSelected] = useState<Pick<Destination, "id" | "name">>();
  const [result, setResult] = useState<Result>();
  const [previous, setPrevious] = useState<Result>();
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
    if (result?.plan) setPrevious(result);
    setTrip(next);
    setError("");
    setResult(undefined);
  }

  async function submit(place?: Pick<Destination, "id" | "name">, changes: TripChanges = {}) {
    const from = location.hash;
    setPending(true);
    setError("");
    try {
      const checked = await api<Result>(place ? "itineraries" : "recommendations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...trip,
          days: Number(trip.days),
          party_size: Number(trip.party_size),
          budget_npr: Number(trip.budget_npr),
          destination_id: place?.id,
          ...changes,
        }),
      });
      if (location.hash !== from) return;
      setSelected(place);
      const durationChanged = checked.days !== Number(trip.days);
      if (durationChanged) setTrip({ ...trip, days: String(checked.days) });
      if (result?.plan) setPrevious(result);
      setResult({
        ...checked,
        estimates: checked.estimates ?? (durationChanged ? undefined : result?.estimates),
        rankings: checked.rankings ?? (durationChanged ? undefined : result?.rankings),
      });
      location.hash = place ? "itinerary" : "destinations";
      if (from === "#itinerary" && result?.entry_id === checked.entry_id) {
        main.current?.focus({ preventScroll: true });
        window.scrollTo(0, 0);
      }
    } catch (e) {
      if (location.hash === from) setError((e as Error).message);
    } finally {
      setPending(false);
    }
  }

  const last = result ?? previous;
  function rebuild() {
    if (selected && last?.destination_id === selected.id) {
      const options = currentOptions(last);
      if (last.days !== Number(trip.days)) options.stops = [];
      return submit(selected, options);
    }
    return submit(selected);
  }

  function choose(place: Destination) {
    if (result) void submit(place);
    else {
      setSelected(place);
      location.hash = "plan";
    }
  }

  return (
    <Layout planning={page === "#plan" || page === "#itinerary" || page === "#nearby"}>
      <main ref={main} tabIndex={-1} id="main-content">
        {page === "#saved" ? (
          <SavedTrips />
        ) : page.startsWith("#saved/") ? (
          <SavedItinerary version={page.slice(7)} />
        ) : browsing && detailId && !/^D[0-9]{2,9}$/.test(detailId) ? (
          <div className="wrap page">
            <p role="alert">Invalid destination link.</p>
            <a className="link" href="#destinations">
              Browse destinations
            </a>
          </div>
        ) : browsing && detailId ? (
          <DestinationPage
            key={detailId}
            id={detailId}
            choose={choose}
            error={error}
            pending={pending}
          />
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
        ) : page === "#nearby" && result?.plan?.nearby?.length && selected ? (
          <Revisions
            uploaded={data?.find((p) => p.id === result.destination_id)?.has_cover}
            result={result}
            plan={result.plan}
            places={result.plan.nearby}
            error={error}
            pending={pending}
            apply={(choice) =>
              submit(selected, {
                ...currentOptions(result),
                stops: [...(result.stops ?? []), choice.edit],
                days: choice.days,
              })
            }
          />
        ) : page === "#itinerary" && result?.plan && selected ? (
          <Itinerary
            trip={trip}
            result={result}
            plan={result.plan}
            pending={pending}
            error={error}
            previous={previous?.destination_id === result.destination_id ? previous : undefined}
            changeEntry={(id) => submit(selected, { ...currentOptions(result), entry_id: id || null })}
            switchTransport={() =>
              submit(selected, {
                ...currentOptions(result),
                early_buses: false,
                outbound: result.plan?.car ? "default" : "private_car",
              })
            }
            revise={(changes) => submit(selected, { ...currentOptions(result), ...changes })}
            alternative={(place) => submit(place, { early_buses: place.early_buses })}
            reset={() => {
              update(initial);
              setSelected(undefined);
              setPrevious(undefined);
            }}
          />
        ) : page === "#plan" ? (
          <div className="wrap page preferences">
            <h1>Tell us about your trip</h1>
            <p>
              Enter your starting city, days and NPR budget{" "}
              {selected
                ? "to plan your trip to " + selected.name + "."
                : "to see ranked destinations across Nepal."}
            </p>
            {selected && last?.destination_id === selected.id && !!last.stops?.length && (
              <p>
                Changing the number of days resets nearby stops.{" "}
                <button
                  type="button"
                  className="link"
                  disabled={pending}
                  onClick={() => submit(selected, { ...currentOptions(last), stops: [] })}
                >
                  Rebuild without added stops
                </button>
              </p>
            )}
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
              submit={rebuild}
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
