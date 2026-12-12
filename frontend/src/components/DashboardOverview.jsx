import { useEffect, useState } from "react";

import { accountRequest } from "../services/destinations.js";

function Breakdown({ title, caption, rows, empty }) {
  return <article className="panel breakdown">
    <h2>{title}</h2>
    <p>{caption}</p>
    {rows.length ? <ol>
      {rows.map(({ name, count }, index) => <li key={index}>
        <span>{name}</span>
        <div aria-hidden="true"><div style={{ width: (100 * count / rows[0].count) + "%" }} /></div>
        <strong>{count}</strong>
      </li>)}
    </ol> : <p className="empty-chart">{empty}</p>}
  </article>;
}

const icons = [
  "M3 20v-2a5 5 0 015-5h3a5 5 0 015 5v2M13 7a3.5 3.5 0 11-7 0 3.5 3.5 0 017 0M17 4a3.5 3.5 0 010 6.5M18 14a5 5 0 013 4v2",
  "M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16M15 5v16",
  "M6 3h12v18l-6-4-6 4z",
  "M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z",
];

export default function DashboardOverview({ token }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    accountRequest(token, "/admin/dashboard", { signal: controller.signal })
      .then((summary) => { if (!controller.signal.aborted) setData(summary); })
      .catch((cause) => { if (!controller.signal.aborted) setError(cause.message); });
    return () => controller.abort();
  }, [token, retry]);

  if (error) return <div role="alert" className="auth-error">{error} <button
    onClick={() => { setError(""); setRetry(retry + 1); }}>Retry overview</button></div>;
  if (!data) return <p role="status">Loading dashboard…</p>;

  const metrics = [
    ["Registered users", data.registered_users, "All accounts"],
    ["Total destinations", data.total_destinations, data.active_destinations + " active"],
    ["Saved trips", data.saved_trips, "Across all accounts"],
    ["Average rating", data.average_rating == null ? "—" : data.average_rating.toFixed(1) + " / 5",
      data.rating_count ? data.rating_count + (data.rating_count === 1 ? " in-app rating" : " in-app ratings") : "No ratings yet"],
  ];
  return <>
    <section className="dashboard-metrics" aria-label="Overview">
      {metrics.map(([label, value, note], index) => <article className="panel" key={label}>
        <div>{label}
          <svg aria-hidden="true" viewBox="0 0 24 24"><path d={icons[index]} /></svg>
        </div>
        <strong>{value}</strong>
        <p>{note}</p>
      </article>)}
    </section>
    <section className="dashboard-charts" aria-label="Destination analytics">
      <Breakdown title="Most saved destinations" caption="Number of distinct trips featuring each place"
        rows={data.most_saved} empty="Places will appear here when travelers save trips." />
      <Breakdown title="Province coverage" caption="Active destinations by province"
        rows={data.provinces} empty="No active destinations yet." />
    </section>
  </>;
}
