import { useEffect, useRef, useState, type FormEvent } from "react";
import { X } from "lucide-react";
import { label, postAuth, type Destination, type Price } from "./api";
import { Source } from "./Destinations";

type Versioned = { version: string; checked_on: string };
export type Place = Destination & Versioned;
export type Rate = Price & Versioned & { destination_id: string; name: string; kind: string | null };
export type Catalog = {
  destinations: Place[];
  prices: Rate[];
  users: number;
  interests: string[];
  evidence: string[];
};
export type Member = {
  id: string;
  name: string;
  email: string;
  is_admin: boolean;
  active_sessions: number;
  created_at: string;
};

type Props = {
  item: Place | Rate | Member;
  catalog: Catalog;
  close: () => void;
  saved: (message: string) => void;
};

function RateFields({ item, evidence }: { item: Rate; evidence: string[] }) {
  const [quote, setQuote] = useState(item.low === null);
  return (
    <>
      <p>
        {item.visitor_category && item.visitor_category + " · "}
        {item.charge_unit} · Prices in NPR
      </p>
      <label>
        Evidence
        <select
          name="evidence"
          defaultValue={item.evidence}
          onChange={(event) => setQuote(event.target.value === "Quote needed")}
        >
          {evidence.map((value) => (
            <option key={value}>{value}</option>
          ))}
        </select>
      </label>
      {quote ? (
        <p className="admin-tip">
          Travelers will see a request for a quote. Saving clears both amounts.
        </p>
      ) : (
        <>
          <div className="amount-fields">
            <label>
              Minimum (NPR)
              <input
                type="number"
                name="low"
                min="0"
                max="10000000"
                required
                defaultValue={item.low ?? ""}
              />
            </label>
            <label>
              Maximum (NPR)
              <input type="number" name="high" min="0" max="10000000" defaultValue={item.high ?? ""} />
            </label>
          </div>
          <small>
            For a fixed price, enter the same amount twice. Leave the maximum blank for a starting price.
          </small>
        </>
      )}
      <label>
        Price notes
        <textarea name="notes" defaultValue={item.notes} required maxLength={1000} rows={3} />
      </label>
    </>
  );
}

export function AdminEditor({ item, catalog, close, saved }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const member = "email" in item;
  const rate = "charge_unit" in item;
  useEffect(() => {
    ref.current?.showModal();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const source = member
      ? {}
      : {
          version: item.version,
          source_url: form.get("source_url"),
          checked_on: form.get("checked_on"),
        };
    let url: string;
    let values: object;
    if (member) {
      url = "users/" + item.id + "/sign-out";
      values = {};
    } else if (rate) {
      url = "prices/" + item.id;
      const low = form.has("low") ? Number(form.get("low")) : null;
      const high = form.get("high") ? Number(form.get("high")) : null;
      if (high !== null && low !== null && high < low) {
        setError("The maximum must be at least the minimum.");
        return;
      }
      values = { ...source, low, high, evidence: form.get("evidence"), notes: form.get("notes") };
    } else {
      url = "destinations/" + item.id;
      const selected = form.getAll("tags");
      const tags = [...new Set([...item.tags, ...catalog.interests])].filter((tag) =>
        selected.includes(tag),
      );
      if (!tags.length) {
        setError("Choose at least one interest.");
        return;
      }
      values = { ...source, description: form.get("description"), access: form.get("access"), tags };
    }
    setBusy(true);
    setError("");
    try {
      await postAuth("admin/" + url, values);
      saved(member ? item.name + " was signed out on all devices." : item.name + " updated.");
    } catch (err) {
      setBusy(false);
      setError((err as Error).message);
    }
  }
  return (
    <dialog
      className="admin-editor"
      ref={ref}
      aria-labelledby="edit-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) close();
      }}
    >
      <form onSubmit={submit} onChange={() => setError("")}>
        <div className="section-head">
          <div>
            <small>
              {member
                ? "Traveler account"
                : (rate ? "Edit price" : "Edit destination") + " · " + item.id}
            </small>
            <h2 id="edit-title">{member ? "Sign out traveler?" : item.name}</h2>
          </div>
          <button type="button" aria-label="Close" onClick={close} disabled={busy}>
            <X />
          </button>
        </div>
        {member ? (
          <p>
            This ends all current sessions for <strong>{item.email}</strong>. They can sign in again with
            their usual login.
          </p>
        ) : (
          <>
            {rate ? (
              <RateFields item={item} evidence={catalog.evidence} />
            ) : (
              <>
                <label>
                  Description
                  <textarea
                    name="description"
                    rows={4}
                    defaultValue={item.description}
                    maxLength={2000}
                    required
                  />
                </label>
                <label>
                  Getting there
                  <textarea
                    name="access"
                    rows={3}
                    defaultValue={item.access}
                    maxLength={1000}
                    required
                  />
                </label>
                <fieldset>
                  <legend>Interests</legend>
                  <div className="interest-options">
                    {catalog.interests.map((tag) => (
                      <label key={tag}>
                        <input
                          type="checkbox"
                          name="tags"
                          value={tag}
                          defaultChecked={item.tags.includes(tag)}
                        />
                        {label(tag)}
                      </label>
                    ))}
                  </div>
                </fieldset>
              </>
            )}
            <label>
              Source URL
              <input
                type="url"
                name="source_url"
                maxLength={2083}
                required
                defaultValue={item.source_url}
              />
            </label>
            <div className="source-check">
              <label>
                Date checked
                <input type="date" name="checked_on" required defaultValue={item.checked_on} />
              </label>
              <Source url={item.source_url} />
            </div>
            <small>Changes apply to new searches and plans as soon as you save.</small>
          </>
        )}
        <div className="editor-footer">
          {error && (
            <p role="alert" className="alert">
              {error}
            </p>
          )}
          <div className="actions">
            <button type="button" className="secondary" disabled={busy} onClick={close}>
              Cancel
            </button>
            <button className="primary" disabled={busy}>
              {busy ? "Please wait…" : member ? "Sign out traveler" : "Save changes"}
            </button>
          </div>
        </div>
      </form>
    </dialog>
  );
}
