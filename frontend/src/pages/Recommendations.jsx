import { useEffect, useRef, useState } from "react";

import ItineraryBuilder from "./ItineraryBuilder.jsx";
import RecommendationRating from "../components/RecommendationRating.jsx";
import Brand from "../components/Brand.jsx";
import { catalogTags, destinationPhoto } from "../services/catalogPresentation.js";
import { getRecommendations } from "../services/destinations.js";

const months = ["January", "February", "March", "April", "May", "June", "July", "August",
  "September", "October", "November", "December"];
const currency = new Intl.NumberFormat("en-NP", { maximumFractionDigits: 2 });
const npr = (amount) => `NPR ${currency.format(Number(amount))}`;

function ResultCard({ token, item, month, days, selected, onSelect, atLimit }) {
  const photo = destinationPhoto({ name_en: item.name });
  const linkedSource = /^https?:\/\//i.test(item.month_source);
  const costNote = item.cost_assumption?.replace(
    /^[^,\r\n]+\.csv, row [^:\r\n]+: estimated daily range /,
    "Estimated daily range: ",
  );
  return (
    <li className="match-card">
      {photo && <img className="match-image" src={photo.src} alt={photo.alt} loading="lazy" />}
      <div className="match-body">
        <span className="match-score">{Math.round(item.score * 100)}% interest match</span>
        <h3>{item.name}</h3>
        <p>{npr(item.estimated_trip_cost_npr)} estimated for {days} {days === 1 ? "day" : "days"}</p>
        <p>{item.within_original_budget ? "Within your budget cap" : `${npr(item.over_budget_npr)} above your original cap`}</p>
        <details>
          <summary>Why this destination?</summary>
          <p><strong>Cost estimate</strong> · {npr(item.estimated_trip_cost_npr)} for {days === 1
            ? "1 day" : `${days} days at ${npr(item.estimated_daily_cost_npr)} per day`}. {costNote}</p>
          <p><strong>Season</strong> · {month ? <>Suitable in {month}. {linkedSource
            ? <a href={item.month_source} target="_blank" rel="noreferrer">View seasonal source</a>
            : item.month_source}</> : "Choose a month to check seasonal suitability."}</p>
          <p><strong>Matching interests</strong> · {item.matched_tags.join(", ") || "None"}</p>
          {item.contributions.length > 0 && <p><strong>Contributions to score</strong> · {item.contributions.map(
            (term) => `${term.tag} +${term.contribution.toFixed(3)}`,
          ).join(", ")}</p>}
          {item.score_note && <p>{item.score_note}</p>}
        </details>
        {token && <RecommendationRating token={token} item={item} />}
        <label className="trip-choice"><input type="checkbox" checked={selected} disabled={!selected && atLimit}
          aria-label={`Include ${item.name} in itinerary`} onChange={() => onSelect(item.destination_id)}/>
          Include in itinerary
        </label>
      </div>
    </li>
  );
}

export default function Recommendations({ session, onSignIn, onSignOut }) {
  const [interests, setInterests] = useState("");
  const [selected, setSelected] = useState([]);
  const [building, setBuilding] = useState(false);
  const buildButton = useRef(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const controller = useRef(null);
  const heading = useRef(null);
  const resultMonth = result?.travel_month ? months[result.travel_month - 1] : null;
  useEffect(() => {
    heading.current?.focus();
    return () => controller.current?.abort();
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    const values = new FormData(event.currentTarget);
    const month = values.get("month");
    const tags = interests.split(",").map((tag) => tag.trim()).filter(Boolean);
    const profile = {
      budget_min_npr: values.get("min"), budget_max_npr: values.get("max"),
      trip_days: Number(values.get("days")), travel_month: month ? Number(month) : null, interests: tags,
    };
    setResult(null);
    setSelected([]);
    setBuilding(false);
    if (Number(profile.budget_min_npr) > Number(profile.budget_max_npr)) {
      setError("Minimum budget must be at or below the maximum budget.");
      return;
    }
    if (!session) { onSignIn(); return; }
    controller.current?.abort();
    const request = new AbortController();
    controller.current = request;
    setLoading(true);
    try {
      const data = await getRecommendations(session.token, profile, request.signal);
      if (!request.signal.aborted) setResult({ ...data, days: profile.trip_days, profile });
    } catch (cause) {
      if (!request.signal.aborted) setError(cause.message || "Could not load recommendations.");
    } finally {
      if (!request.signal.aborted) setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="site-header"><div className="header-inner">
        <Brand /><a href="#destinations">Explore destinations</a>
        {session && <a href="#my-trips">My trips</a>}
        <button className="header-auth-action" type="button" onClick={session ? onSignOut : onSignIn}>
          {session ? "Sign out" : "Sign in"}
        </button>
      </div></header>
      <main className="recommendations">
        {building && session && <ItineraryBuilder selected={result.results.filter((item) => selected.includes(item.destination_id))}
          profile={result.profile} token={session.token} onBack={() => { setBuilding(false); requestAnimationFrame(() => buildButton.current?.focus()); }}/> }
        <div hidden={building}>
        <div className="match-heading">
          <p className="eyebrow">Trip preferences</p>
          <h1 ref={heading} tabIndex={-1}>Personalized recommendations</h1>
          <p>Find places that fit your total budget and interests. Choose a month to check seasonal suitability.</p>
        </div>
        <form className="catalog-filters preference-form" aria-label="Trip preferences" onSubmit={submit}>
          <div className="preference-fields">
            <label>Minimum budget (NPR)<input type="number" name="min" required min="0" step="0.01" defaultValue="0" /></label>
            <label>Maximum budget (NPR)<input type="number" name="max" required min="0" step="0.01" placeholder="e.g. 40000" /></label>
            <label>Trip days<input type="number" name="days" min="1" max="32767" step="1" required defaultValue="3" /></label>
            <label>Travel month (optional)<select name="month" defaultValue="">
              <option value="">Any month</option>
              {months.map((month, i) => <option value={i + 1} key={month}>{month}</option>)}
            </select></label>
          </div>
          <label>Interests<input value={interests} onChange={(e) => setInterests(e.target.value)}
            aria-describedby="interest-help" placeholder="e.g. trekking, nature" /></label>
          <span id="interest-help">Separate tags with commas. Repeat an interest to give it more weight.</span>
          <div className="interest-choices" aria-label="Interest suggestions">
            {catalogTags.map((tag) => <button key={tag} type="button" aria-label={`Add ${tag}`}
              onClick={() => setInterests((current) => [current.trim().replace(/,+$/, ""), tag].filter(Boolean).join(", "))}>{tag} +</button>)}
          </div>
          <button className="primary-action" disabled={loading}>
            {loading ? "Finding destinations…" : session ? "Find destinations" : "Sign in to find destinations"}
          </button>
        </form>
        {error && <p role="alert" className="auth-error">{error}</p>}
        <div role="status" className="match-summary">
          {loading && "Finding destinations…"}
          {result && <>
            <h2>{result.results.length === 1 ? "1 matching destination"
              : result.results.length ? `${result.results.length} matching destinations` : "No matching destinations"}</h2>
            <p>{resultMonth ? `${resultMonth} · ${result.season}` : "Any month · Season unchecked"} · Original cap {npr(result.original_cap_npr)}</p>
            {result.budget_relaxed && <p>Fewer than three places fit the original cap. We also checked up to {npr(result.effective_cap_npr)} (+20%).</p>}
            {!result.results.length && <p>{result.candidates_before_budget
              ? "Try a higher budget or fewer days."
              : resultMonth ? "No destination has both a cost estimate and confirmed suitability for this month. Try another month."
              : "No active destination has a cost estimate."}</p>}
          </>}
        </div>
        {result?.results.length > 0 && <div className="trip-selection">
          <span aria-live="polite">{selected.length} of 20 stops selected</span>
          {result.days > 31 ? <p>Choose up to 31 trip days to generate an itinerary.</p>
            : <button ref={buildButton} className="primary-action" type="button" disabled={!selected.length}
                onClick={() => setBuilding(true)}>Plan selected stops</button>}
        </div>}
        {result?.results.length > 0 && <ol className="match-grid">
          {result.results.map((item) => <ResultCard token={session?.token} key={item.destination_id} item={item} days={result.days}
            selected={selected.includes(item.destination_id)} atLimit={selected.length >= 20}
            onSelect={(id) => setSelected((current) => current.includes(id) ? current.filter((value) => value !== id) : [...current, id])} month={resultMonth} />)}
        </ol>}
        </div>
      </main>
    </div>
  );
}
