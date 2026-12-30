import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Archive,
  ArchiveRestore,
  Banknote,
  Calculator,
  CircleHelp,
  MapPin,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  UsersRound,
} from "lucide-react";
import type { Access } from "./Account";
import { Layout } from "./Layout";
import { label, postAuth, useCatalog } from "./api";
import { Photo } from "./Destinations";
import { DestinationEditor, type DestinationAction } from "./DestinationEditor";
import { AdminEditor, type Catalog, type Rate, type Member } from "./AdminEditor";
import "./admin.css";

const tabs = [
  { name: "Destinations", icon: MapPin },
  { name: "Prices", icon: Banknote },
  { name: "Quotes needed", icon: CircleHelp },
  { name: "Simulated estimates", icon: Calculator },
  { name: "Users", icon: UsersRound },
] as const;
type Tab = (typeof tabs)[number]["name"];

function formatRate(rate: Rate) {
  if (rate.low === null) return "Quote needed";
  const low = rate.low.toLocaleString("en-US");
  if (rate.high === null) return "From NPR " + low;
  return "NPR " + low + (rate.high !== rate.low ? "–" + rate.high.toLocaleString("en-US") : "");
}

function UserList({ search, edit }: { search: string; edit: (member: Member) => void }) {
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState<{ users: Member[]; total: number }>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(
      () => {
        postAuth<{ users: Member[]; total: number }>("admin/users", { query: search, offset })
          .then((data) => {
            if (active) setPage(data);
          })
          .catch((err) => {
            if (active) setError(err.message);
          });
      },
      search ? 220 : 0,
    );
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [search, offset]);
  if (error)
    return (
      <p role="alert" className="alert">
        {error}
      </p>
    );
  if (!page)
    return (
      <p role="status" className="admin-empty">
        Loading accounts…
      </p>
    );
  if (!page.total)
    return (
      <p role="status" className="admin-empty">
        No matching accounts.
      </p>
    );
  function turn(next: number) {
    setPage(undefined);
    setOffset(next);
  }
  return (
    <>
      {page.users.map((member) => (
        <div className="admin-row member-row" key={member.id}>
          <div className="admin-title">
            <span className="member-initial">{member.name.charAt(0).toUpperCase()}</span>
            <div>
              <strong>{member.name}</strong>
              <p>{member.email}</p>
            </div>
          </div>
          <div>
            <strong>{member.is_admin ? "Admin" : "Traveler"}</strong>
            <p>
              Joined {new Date(member.created_at).toLocaleDateString("en-GB", { dateStyle: "medium" })}
            </p>
          </div>
          <p>
            {member.active_sessions} active {member.active_sessions === 1 ? "session" : "sessions"}
          </p>
          {!member.is_admin && member.active_sessions > 0 && (
            <button className="secondary" onClick={() => edit(member)}>
              Sign out
            </button>
          )}
        </div>
      ))}
      {page.total > 20 && (
        <div className="actions admin-pages">
          <button className="link" disabled={!offset} onClick={() => turn(offset - 20)}>
            Previous
          </button>
          <p>
            {offset + 1}–{offset + page.users.length} of {page.total}
          </p>
          <button
            className="link"
            disabled={offset + 20 >= page.total}
            onClick={() => turn(offset + 20)}
          >
            Next
          </button>
        </div>
      )}
    </>
  );
}

function Dashboard() {
  const { data, error, retry } = useCatalog<Catalog>("auth/admin/catalog");
  const [tab, setTab] = useState<Tab>("Destinations");
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("");
  const [editing, setEditing] = useState<Rate | Member>();
  const [destination, setDestination] = useState<DestinationAction>();
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  function change(next: Tab, destination = "") {
    setTab(next);
    window.scrollTo(0, 0);
    setFilter(destination);
    setQuery("");
    setNotice("");
  }
  function reload(message = "") {
    setNotice(message);
    window.scrollTo(0, 0);
    setRevision((n) => n + 1);
    retry();
  }
  if (error)
    return (
      <p className="alert" role="alert">
        {error}{" "}
        <button className="link" onClick={() => location.reload()}>
          Reload
        </button>
      </p>
    );
  if (!data) return <p role="status">Loading the admin panel…</p>;
  const destinationNames = new Map(data.destinations.map((place) => [place.id, place.name]));
  const quotes = data.prices.filter((price) => price.low === null);
  const assumptions = data.prices.filter((price) => price.assumption);
  const counts = [
    data.destinations.length,
    data.prices.length,
    quotes.length,
    assumptions.length,
    data.users,
  ];
  const search = query.toLowerCase().trim();
  const places = data.destinations.filter(
    (place) =>
      (!filter || place.status === filter) &&
      [place.id, place.name, place.district, ...place.tags].join(" ").toLowerCase().includes(search),
  );
  const simulations = tab === "Simulated estimates";
  const showRates = tab === "Prices" || tab === "Quotes needed" || simulations;
  const rates = (simulations ? assumptions : tab === "Prices" ? data.prices : quotes).filter(
    (rate) =>
      (!filter || filter === rate.destination_id) &&
      [
        rate.id,
        rate.name,
        rate.mode,
        rate.kind,
        rate.visitor_category,
        rate.evidence,
        destinationNames.get(rate.destination_id),
      ]
        .join(" ")
        .toLowerCase()
        .includes(search),
  );
  const placeholder =
    tab === "Users"
      ? "Search name or email"
      : showRates
        ? "Search item, price ID or evidence"
        : "Search destination, district or interest";
  return (
    <>
      <div className="section-head">
        <div>
          <h1>Admin panel</h1>
          <p>Manage TripSathi’s travel catalog and user sessions.</p>
        </div>
        <button className="secondary" onClick={() => reload()}>
          <RefreshCw /> Refresh
        </button>
      </div>
      <div className="admin-tabs" role="group" aria-label="Admin sections">
        {tabs.map(({ name, icon: Icon }, index) => (
          <button key={name} aria-pressed={name === tab} onClick={() => change(name)} className="panel">
            <Icon aria-hidden="true" />
            <span>{name}</span>
            <strong>{counts[index]}</strong>
          </button>
        ))}
      </div>
      {notice && (
        <p role="status" className="admin-notice">
          {notice}
        </p>
      )}
      <section className="panel admin-list" aria-label={tab}>
        <div className="admin-tools">
          <h2>{tab}</h2>
          {tab === "Destinations" && (
            <>
              <button className="primary add-place" onClick={() => setDestination({ action: "create" })}>
                <Plus /> Add destination
              </button>
              <select
                aria-label="Filter by status"
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
              >
                <option value="">All statuses</option>
                <option value="published">Published</option>
                <option value="draft">Drafts</option>
                <option value="archived">Archived</option>
              </select>
            </>
          )}
          {showRates && (
            <select
              aria-label="Filter by destination"
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
            >
              <option value="">All destinations</option>
              {data.destinations.map((place) => (
                <option key={place.id} value={place.id}>
                  {place.name}
                </option>
              ))}
            </select>
          )}
          <label className="control">
            <Search />
            <input
              aria-label={placeholder}
              type="search"
              placeholder={placeholder}
              maxLength={254}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </label>
        </div>
        {simulations && (
          <p className="admin-tip">
            These planning assumptions apply when a rate or capacity is missing. Edit a row to replace it
            with a sourced price.
          </p>
        )}
        {tab === "Users" ? (
          <UserList key={revision + ":" + search} search={search} edit={setEditing} />
        ) : showRates ? (
          rates.map((rate) => (
            <div className="admin-row rate-row" key={rate.id}>
              <div>
                <strong>{rate.name}</strong>
                <p>
                  {rate.id} · {destinationNames.get(rate.destination_id)}
                </p>
              </div>
              <div>
                <strong>{rate.mode || rate.kind || "Activity"}</strong>
                <p>
                  {simulations
                    ? rate.simulation
                      ? "Simulation active"
                      : "Using catalog price"
                    : rate.visitor_category || rate.evidence}
                </p>
              </div>
              <div>
                <strong className={rate.low === null ? "needs-quote" : ""}>
                  {formatRate(simulations ? { ...rate, ...rate.assumption } : rate)}
                </strong>
                <p>{simulations && rate.simulation ? rate.simulation.unit : rate.charge_unit}</p>
                {simulations && rate.assumption?.capacity && (
                  <p>Assume {rate.assumption.capacity} people each</p>
                )}
              </div>
              <button
                className="secondary"
                aria-label={"Edit price " + rate.id}
                onClick={() => setEditing(rate)}
              >
                <Pencil /> Edit
              </button>
            </div>
          ))
        ) : (
          places.map((place) => {
            const missing = quotes.filter((rate) => rate.destination_id === place.id).length;
            const hasPrices = data.prices.some((rate) => rate.destination_id === place.id);
            const archived = place.status === "archived";
            return (
              <div className="admin-row place-row" key={place.id}>
                <div className="admin-title">
                  <Photo id={place.id} uploaded={place.has_cover} version={place.version} />
                  <div>
                    <strong>{place.name}</strong>
                    <p>
                      {place.id} · {place.district}
                    </p>
                  </div>
                </div>
                <div className="place-state">
                  <span className={"listing-status " + place.status}>{label(place.status)}</span>
                  <p>
                    {archived
                      ? "Hidden from travelers"
                      : place.planning_available
                        ? "Trip planning available"
                        : "Listing only"}
                  </p>
                </div>
                {hasPrices ? (
                  <button
                    className="link price-link"
                    onClick={() => change(missing ? "Quotes needed" : "Prices", place.id)}
                  >
                    {missing
                      ? missing + (missing === 1 ? " quote needed" : " quotes needed")
                      : "View prices"}
                  </button>
                ) : (
                  <p className="no-prices">No prices yet</p>
                )}
                <div className="actions place-actions">
                  {archived ? (
                    <button
                      className="secondary"
                      aria-label={"Restore " + place.name}
                      onClick={() => setDestination({ action: "restore", place })}
                    >
                      <ArchiveRestore /> Restore
                    </button>
                  ) : (
                    <>
                      {place.status === "draft" && (
                        <button
                          className="primary"
                          aria-label={"Publish " + place.name}
                          onClick={() => setDestination({ action: "publish", place })}
                        >
                          Publish
                        </button>
                      )}
                      <button
                        className="secondary"
                        aria-label={"Edit " + place.name}
                        onClick={() => setDestination({ action: "edit", place })}
                      >
                        <Pencil /> Edit
                      </button>
                      <button
                        className="link archive-place"
                        aria-label={"Archive " + place.name}
                        onClick={() => setDestination({ action: "archive", place })}
                      >
                        <Archive /> Archive
                      </button>
                    </>
                  )}
                </div>
              </div>
            );
          })
        )}
        {tab !== "Users" && !(showRates ? rates : places).length && (
          <p className="admin-empty" role="status">
            No matching records.{" "}
            <button className="link" onClick={() => change(tab)}>
              Clear filters
            </button>
          </p>
        )}
      </section>
      {destination && (
        <DestinationEditor
          selection={destination}
          interests={data.interests}
          close={() => setDestination(undefined)}
          saved={(message) => {
            setDestination(undefined);
            setFilter("");
            setQuery("");
            reload(message);
          }}
        />
      )}
      {editing && (
        <AdminEditor
          item={editing}
          catalog={data}
          close={() => setEditing(undefined)}
          saved={(message) => {
            setEditing(undefined);
            reload(message);
          }}
        />
      )}
    </>
  );
}

function Admin() {
  const [access, setAccess] = useState<Access>();
  return (
    <Layout onAccess={setAccess}>
      <main className="wrap page admin" id="main-content" tabIndex={-1}>
        {access === "admin" ? (
          <Dashboard />
        ) : !access ? (
          <p role="status">Checking admin access…</p>
        ) : (
          <section className="panel admin-access">
            <ShieldCheck />
            <h1>Admin panel</h1>
            {access === "guest" ? (
              <>
                <p>Sign in with your administrator account to manage TripSathi.</p>
                <a href="/admin?signin" className="primary">
                  Sign in to continue
                </a>
              </>
            ) : access === "traveler" ? (
              <>
                <p>You’re signed in as a Traveler. Only admins can manage the catalog and users.</p>
                <a href="/" className="secondary">
                  Return to TripSathi
                </a>
              </>
            ) : (
              <>
                <p>Couldn’t check your account.</p>
                <button className="secondary" onClick={() => location.reload()}>
                  Try again
                </button>
              </>
            )}
          </section>
        )}
      </main>
    </Layout>
  );
}

createRoot(document.getElementById("root")!).render(<Admin />);
