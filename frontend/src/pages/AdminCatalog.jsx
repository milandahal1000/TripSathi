import { useEffect, useRef, useState } from "react";

import Brand from "../components/Brand.jsx";
import { adminDestinations } from "../services/destinations.js";

// Groups mirror the catalog record and keep the most common edits first.
const groups = [
  ["Destination", [
    ["name_en", "English name"], ["name_ne", "Nepali name"], ["district", "District"],
    ["province", "Province"], ["tags", "Interest tags (separate with semicolons)"],
    ["description", "Description", "textarea"],
  ]],
  ["Location and travel", [
    ["region", "Region"], ["location", "Location"], ["category", "Category"],
    ["latitude", "Latitude", "number"], ["longitude", "Longitude", "number"],
    ["altitude_m", "Altitude (metres)", "number"], ["difficulty", "Difficulty"],
    ["nearest_transport_hub", "Nearest transport hub"], ["travel_from_kathmandu", "Travel from Kathmandu"],
    ["typical_stay_days", "Typical stay (days)", "number"], ["visit_duration_minutes", "Visit duration (minutes)", "number"],
    ["daily_budget_tier", "Budget tier", ["", "Low", "Medium", "High"]],
    ["estimated_daily_cost_npr", "Estimated daily cost (NPR)", "number"], ["cost_assumption", "Cost assumption"],
  ]],
  ["Sources and verification", [
    ["data_status", "Verification status", ["unknown", "approximate", "partly_verified", "verified"]],
    ["source_reference", "Source reference"], ["source_url", "Source URL", "url"],
    ["source_retrieved_at", "Source retrieval date", "date"], ["source_license", "Source license"],
    ["verified_fields", "Verified fields (separate with semicolons)"], ["notes", "Notes", "textarea"],
  ]],
];

function fieldText(record, key) {
  const value = record?.[key];
  return Array.isArray(value) ? value.join("; ") : String(value ?? (key === "data_status" ? "unknown" : ""));
}

function DestinationEditor({ record, token, onSaved, onClose }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function save(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = record ? {} : { id: form.get("id").trim() };
    for (const [, fields] of groups) {
      for (const [key] of fields) {
        const value = form.get(key).trim();
        if (value === fieldText(record, key)) continue;
        body[key] = ["tags", "verified_fields"].includes(key)
          ? value.split(";").map((tag) => tag.trim()).filter(Boolean)
          : value || null;
      }
    }
    if (!Object.keys(body).length) return onClose();
    setBusy(true);
    setError("");
    try {
      const saved = await adminDestinations(token, record ? `/${encodeURIComponent(record.id)}` : "", {
        method: record ? "PATCH" : "POST", body,
      });
      onSaved(`Saved ${saved.name_en} (${saved.id}).`);
    } catch (cause) {
      setBusy(false);
      setError(cause.message);
    }
  }
  return (
    <form className="admin-editor catalog-filters" onSubmit={save}>
      <h2>{record ? `Edit ${record.id}` : "Add destination"}</h2>
      <fieldset disabled={busy}>
        {!record && <label>Destination ID<input autoFocus name="id" required maxLength={20} pattern="[A-Za-z0-9_\-]+" title="Use letters, numbers, hyphens or underscores." /></label>}
        {groups.map(([legend, fields]) => (
          <fieldset className="admin-fields" key={legend}>
            <legend>{legend}</legend>
            {fields.map(([key, label, type = "text"]) => {
              const props = { name: key, defaultValue: fieldText(record, key) };
              return <label key={key}>{label}
                {Array.isArray(type)
                  ? <select {...props}>{type.map((v) => <option key={v} value={v}>{v.replaceAll("_", " ") || "Unknown"}</option>)}</select>
                  : type === "textarea" ? <textarea {...props} rows={2} />
                  : <input {...props} autoFocus={Boolean(record) && key === "name_en"} type={type}
                      step={type === "number" ? "any" : undefined} required={key === "name_en"} />}
              </label>;
            })}
          </fieldset>
        ))}
      </fieldset>
      {error && <p role="alert" className="auth-error">{error}</p>}
      <div className="admin-actions">
        <button className="primary-action" disabled={busy}>{busy ? "Saving…" : "Save destination"}</button>
        <button className="text-action" type="button" onClick={onClose} disabled={busy}>Cancel</button>
      </div>
    </form>
  );
}

export default function AdminCatalog({ token, onSignOut }) {
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editor, setEditor] = useState(null);
  const [confirmId, setConfirmId] = useState(null);
  const [busy, setBusy] = useState(false);
  const title = useRef(null);
  useEffect(() => { if (!editor) title.current?.focus(); }, [editor]);
  useEffect(() => {
    const controller = new AbortController();
    setResult(null);
    setError("");
    adminDestinations(token, `?include_inactive=true&page=${page}&page_size=12`, { signal: controller.signal })
      .then((data) => { if (!controller.signal.aborted) setResult(data); })
      .catch((cause) => { if (!controller.signal.aborted) setError(cause.message); });
    return () => controller.abort();
  }, [page, revision, token]);

  function refresh(message) {
    setEditor(null);
    setConfirmId(null);
    setNotice(message);
    setRevision((n) => n + 1);
  }
  async function deactivate(item) {
    setBusy(true);
    setError("");
    try {
      await adminDestinations(token, `/${encodeURIComponent(item.id)}`, { method: "DELETE" });
      refresh(`Deactivated ${item.name_en}. It is now hidden from travelers.`);
      title.current?.focus();
    } catch (cause) { setError(cause.message); }
    finally { setBusy(false); }
  }

  return <div className="app-shell">
    <header className="site-header"><div className="header-inner">
      <Brand /><a href="#destinations">Traveler catalog</a>
      <button className="header-auth-action" onClick={onSignOut}>Sign out</button>
    </div></header>
    <main className="admin-main catalog-section">
      <div className="section-heading">
        <h1 tabIndex={-1} ref={title}>Manage destinations</h1>
        {!editor && <button className="primary-action" onClick={() => { setNotice(""); setEditor({}); }}>Add destination</button>}
      </div>
      {notice && <p className="auth-notice" role="status">{notice}</p>}
      {editor ? <DestinationEditor token={token} record={editor.record} onSaved={refresh} onClose={() => setEditor(null)} /> :
      <>
        {error && <p role="alert" className="auth-error">{error} <button onClick={() => setRevision((n) => n + 1)}>Reload list</button></p>}
        {!result && !error && <p role="status">Loading destinations…</p>}
        {result && <>
          <p className="catalog-result-count">{result.total} destinations including inactive records</p>
          {!result.items.length && <p>No destinations yet.</p>}
          <ul className="admin-records">
            {result.items.map((item) => <li key={item.id}>
              <div><strong>{item.name_en}</strong><p>{[item.id, item.province, item.is_active ? "Active" : "Inactive"].filter(Boolean).join(" · ")}</p></div>
              <div className="admin-actions">
                {confirmId === item.id ? <>
                  <span>Hide {item.name_en} from travelers?</span>
                  <button disabled={busy} onClick={() => deactivate(item)}>Confirm deactivation</button>
                  <button disabled={busy} onClick={() => setConfirmId(null)}>Cancel</button>
                </> : <>
                  <button aria-label={`Edit ${item.name_en}`} disabled={busy} onClick={() => { setConfirmId(null); setNotice(""); setEditor({ record: item }); }}>Edit</button>
                  {item.is_active && <button aria-label={`Deactivate ${item.name_en}`} disabled={busy} onClick={() => { setNotice(""); setConfirmId(item.id); }}>Deactivate</button>}
                </>}
              </div>
            </li>)}
          </ul>
          {result.total_pages > 1 && <nav className="catalog-pagination" aria-label="Admin catalog pages">
            <button disabled={page <= 1 || busy} onClick={() => { setPage(page-1); setConfirmId(null); }}>Previous</button>
            <span>Page {page} of {result.total_pages}</span>
            <button disabled={page >= result.total_pages || busy} onClick={() => { setPage(page+1); setConfirmId(null); }}>Next</button>
          </nav>}
        </>}
      </>}
    </main>
  </div>;
}
