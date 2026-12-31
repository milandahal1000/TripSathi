import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { ArrowLeft, ArrowRight, Compass } from "lucide-react";
import { api, useCatalog, type Destination, type Trip, type TripChanges, type Result } from "./api";
import { Layout } from "./Layout";
import { NotFound } from "./NotFound";
import { DestinationPage, Gallery, Loading } from "./Destinations";
import { Recommendations } from "./Recommendations";
import { TripForm } from "./TripForm";
import { Itinerary, SavedItinerary } from "./Itinerary";
import { SavedTrips } from "./SavedTrips";
import { Revisions } from "./Revisions";
import { lastRequest, rememberPlan } from "./planRequest";

type Place = Pick<Destination, "id" | "name">;
type Draft = { trip: Trip; place?: Place; result?: Result };
type Built = Required<Draft>;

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

function PlanRecovery({ hasPlan, restore }: { hasPlan: boolean; restore: (plan: Built) => void }) {
  const [request, setRequest] = useState(() => hasPlan ? undefined : lastRequest());
  const [error, setError] = useState("");

  useEffect(() => {
    if (!request) return;
    let active = true;
    api<Result>("itineraries", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    }).then(
      (result) => {
        if (!active) return;
        restore({
          result,
          place: { id: result.destination_id!, name: result.destination! },
          trip: {
            origin: result.origin,
            days: String(result.days),
            party_size: String(result.party_size),
            budget_npr: String(result.budget_npr),
            interests: result.interests,
            preferences: "",
          },
        });
      },
      (e: Error) => { if (active) setError(e.message); },
    );
    return () => { active = false; };
  }, [request, restore]);

  if (request && !error) return <p className="wrap page" role="status">Rebuilding your itinerary…</p>;
  return (
    <section className="wrap page">
      <h1>
        {error
          ? "Couldn’t restore your trip"
          : hasPlan ? "No nearby stops available" : "No itinerary in this tab yet"}
      </h1>
      {error && (
        <p role="alert">
          {error}{" "}
          <button className="link" onClick={() => {
            setError("");
            setRequest(lastRequest());
          }}>
            Try again
          </button>
        </p>
      )}
      <div className="actions">
        {hasPlan && <a className="primary" href="#itinerary">Back to itinerary</a>}
        <a className="secondary" href="#plan">Plan a trip</a>
        <a className="secondary" href="#saved">Saved trips</a>
      </div>
    </section>
  );
}

function Planner() {
  const [page, setPage] = useState(location.hash);
  const [draft, setDraft] = useState<Draft>({ trip: initial });
  const [built, setBuilt] = useState<Built>();
  const [query, setQuery] = useState("");
  const galleryScroll = useRef(0);
  const [transportError, setTransportError] = useState("");
  const [previous, setPrevious] = useState<Result>();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const { data, ...catalog } = useCatalog<Destination[]>("destinations");
  const detailId = /^#destinations\/(D[0-9]{2,9})$/.exec(page)?.[1];
  const browsing = page === "#destinations" || !!detailId;
  const viewing = page === "#itinerary" || page === "#nearby";
  const planning = page === "#plan" || viewing;
  // Edits belong to the draft. Back and all itinerary actions use the inputs
  // that generated the displayed plan, even if the draft has since changed.
  const { trip, place: selected, result } = (viewing ? built : draft) ?? { trip: initial };
  const saved = page === "#saved" || page.startsWith("#saved/");
  const main = useRef<HTMLElement>(null);

  useEffect(() => {
    function navigate() {
      if (location.hash.startsWith("#destinations/")) galleryScroll.current = window.scrollY;
      setPage(location.hash);
      setError("");
      setTransportError("");
    }
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);

  useLayoutEffect(() => {
    if (page) main.current?.focus({ preventScroll: true });
    window.scrollTo(0, page === "#destinations" ? galleryScroll.current : 0);
    if (!page.startsWith("#destinations/")) galleryScroll.current = 0;
  }, [page]);

  const restore = useCallback((plan: Built) => {
    setBuilt(plan);
    setDraft(plan);
  }, []);

  function update(next: Trip) {
    setDraft({ trip: next, place: selected });
    setError("");
  }

  async function submit(place?: Place, changes: TripChanges = {}, action?: "transport") {
    const from = location.hash;
    setPending(true);
    setError("");
    setTransportError("");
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
      const durationChanged = checked.days !== Number(trip.days);
      const nextTrip = { ...trip, days: String(checked.days) };
      const next = {
        ...checked,
        estimates: checked.estimates ?? (durationChanged ? undefined : result?.estimates),
        rankings: checked.rankings ?? (durationChanged ? undefined : result?.rankings),
      };
      setDraft({ trip: nextTrip, place, result: next });
      if (place && next.plan) {
        setPrevious(built?.result);
        setBuilt({ place, trip: nextTrip, result: next });
        rememberPlan(next);
      } else {
        setQuery("");
      }
      location.hash = place ? "itinerary" : "destinations";
      if (from === "#destinations" || (from === "#itinerary" && result?.entry_id === checked.entry_id)) {
        main.current?.focus({ preventScroll: true });
        window.scrollTo(0, 0);
      }
    } catch (e) {
      if (location.hash === from) {
        const message = (e as Error).message;
        if (action === "transport") setTransportError(message);
        else setError(message);
      }
    } finally {
      setPending(false);
    }
  }

  const last = result ?? built?.result;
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
      setDraft({ trip, place });
      location.hash = "plan";
    }
  }

  return (
    <Layout active={browsing ? "explore" : planning ? "plan" : saved ? "saved" : undefined}>
      <main ref={main} tabIndex={-1} id="main-content">
        {page === "#saved" ? (
          <SavedTrips />
        ) : page.startsWith("#saved/") ? (
          <SavedItinerary version={page.slice(7)} />
        ) : detailId ? (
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
                preferences={trip.preferences}
                tryDays={(days) => submit(undefined, { days })}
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
                query={query}
                setQuery={setQuery}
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
            transportError={transportError}
            previous={previous?.destination_id === result.destination_id ? previous : undefined}
            changeEntry={(id) => submit(selected, { ...currentOptions(result), entry_id: id || null })}
            switchTransport={() =>
              submit(selected, {
                ...currentOptions(result),
                early_buses: false,
                outbound: result.plan?.car ? "default" : "private_car",
              }, "transport")
            }
            revise={(changes) => submit(selected, { ...currentOptions(result), ...changes })}
            alternative={(place) => submit(place, { early_buses: place.early_buses })}
            reset={() => {
              setDraft({ trip: initial });
              setPrevious(undefined);
              setBuilt(undefined);
              rememberPlan();
              setQuery("");
            }}
          />
        ) : viewing ? (
          <PlanRecovery key={built ? "nearby" : "restore"} hasPlan={!!built} restore={restore} />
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
                setDraft({ trip });
                setError("");
              }}
              submit={rebuild}
            />
          </div>
        ) : page === "" || page === "#home" ? (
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
                srcSet="/photos/hero-480.webp 480w, /photos/hero-800.webp 800w, /photos/hero-1376.webp 1376w"
                sizes="(max-width: 767px) calc(100vw - 32px), (max-width: 1023px) 45vw, min(53vw, 630px)"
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
        ) : (
          <NotFound />
        )}
      </main>
    </Layout>
  );
}

createRoot(document.getElementById("root")!).render(<Planner />);
