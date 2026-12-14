import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowLeft, Eye, MapPin, X } from "lucide-react";
import { label, postAuth } from "./api";
import { fallbackPhoto, Photo, Source } from "./Destinations";
import type { Place } from "./AdminEditor";

export type DestinationAction =
  | { action: "create"; place?: undefined }
  | { action: "edit" | "publish" | "archive" | "restore"; place: Place };

type Props = {
  selection: DestinationAction;
  interests: string[];
  close: () => void;
  saved: (message: string) => void;
};

export function DestinationEditor({ selection, interests, close, saved }: Props) {
  const { place, action } = selection;
  const dialog = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const [busy, setBusy] = useState(false);
  const [reading, setReading] = useState(false);
  const [error, setError] = useState("");
  const [preview, setPreview] = useState(action === "publish");
  const [cover, setCover] = useState<string | null>();
  const hasPhoto = !!cover || (cover === undefined && place?.has_cover);
  const [fields, setFields] = useState({
    name: place?.name ?? "",
    district: place?.district ?? "",
    hub: place?.hub ?? "",
    tags: place?.tags ?? [],
    description: place?.description ?? "",
    access: place?.access ?? "",
    source_url: place?.source_url ?? "",
    checked_on: place?.checked_on ?? "",
  });
  const confirm = action === "archive" || action === "restore";
  const published = place?.status === "published";
  const title =
    action === "archive"
      ? "Archive destination?"
      : action === "restore"
        ? "Restore as a draft?"
        : preview
          ? "Traveler preview"
          : place
            ? "Edit destination"
            : "Add destination";

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
    dialog.current?.scrollTo(0, 0);
  }, [preview]);

  function field(key: Exclude<keyof typeof fields, "tags">) {
    return {
      name: key,
      required: true,
      value: fields[key],
      onChange: (event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
        setFields({ ...fields, [key]: event.target.value }),
    };
  }

  function selectCover(file?: File) {
    if (!file) return;
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 5 * 1024 * 1024) {
      setError("Choose a JPEG, PNG or WebP photo up to 5 MB.");
      return;
    }
    setReading(true);
    const reader = new FileReader();
    reader.onload = () => setCover(String(reader.result));
    reader.onerror = () => setError("Couldn’t read that photo. Choose another file.");
    reader.onloadend = () => setReading(false);
    reader.readAsDataURL(file);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || reading) return;
    const intent = ((event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement)?.value;
    if (!confirm && !fields.tags.length) {
      setError("Choose at least one interest.");
      return;
    }
    if (intent === "preview") {
      setPreview(true);
      return;
    }
    const path = "admin/destinations" + (place ? "/" + place.id : "");
    setBusy(true);
    setError("");
    try {
      if (confirm || action === "publish") {
        await postAuth(path + "/" + action, { version: place.version });
        const result =
          action === "archive" ? "archived" : action === "restore" ? "restored as a draft" : "published";
        saved(place.name + " " + result + ".");
      } else {
        const publish = preview && !published;
        await postAuth(path, {
          ...fields,
          version: place?.version,
          publish,
          cover: cover ? cover.split(",")[1] : cover,
        });
        saved(
          fields.name.trim() +
            (published ? " updated." : publish ? " published." : " saved as a draft."),
        );
      }
    } catch (err) {
      setBusy(false);
      setError((err as Error).message);
    }
  }

  const photo =
    cover === undefined && place?.has_cover ? (
      <Photo id={place.id} uploaded version={place.version} />
    ) : (
      <img className="photo" src={cover || fallbackPhoto(place?.id)} alt="" />
    );
  return (
    <dialog
      className="admin-editor destination-editor"
      ref={dialog}
      aria-labelledby="destination-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) close();
      }}
    >
      <form onSubmit={submit} onChangeCapture={() => setError("")}>
        <div className="section-head">
          <div>
            <small>{place ? place.id + " · " + label(place.status) : "Travel catalog"}</small>
            <h2 id="destination-title" tabIndex={-1} ref={heading}>
              {title}
            </h2>
          </div>
          <button type="button" aria-label="Close" onClick={close} disabled={busy}>
            <X />
          </button>
        </div>
        {confirm ? (
          <p>
            <strong>{place.name}</strong>{" "}
            {action === "archive"
              ? "will be hidden from travelers, recommendations and trip plans. Its photo, prices and routes will be kept. You can restore it at any time."
              : "will return to your drafts. Travelers won’t see it until you publish it again."}
          </p>
        ) : preview ? (
          <div className="place-preview">
            {photo}
            <span className="location">
              <MapPin /> {fields.district} district
            </span>
            <h2>{fields.name}</h2>
            <p>
              {fields.description} <Source url={fields.source_url} />
            </p>
            <p>{fields.access}</p>
            <div className="tags">
              {fields.tags.map((tag) => (
                <span key={tag}>{label(tag)}</span>
              ))}
            </div>
            {!place?.planning_available && (
              <p className="planning-note">Trip planning isn’t available yet.</p>
            )}
          </div>
        ) : (
          <>
            <fieldset className="place-fields" disabled={busy}>
              <legend>Basic information</legend>
              <label>
                Destination name
                <input {...field("name")} maxLength={120} placeholder="e.g. Ilam" />
              </label>
              <div className="amount-fields">
                <label>
                  District
                  <input {...field("district")} maxLength={100} />
                </label>
                <label>
                  Planning hub
                  <input {...field("hub")} maxLength={100} readOnly={place?.hub_locked} />
                </label>
              </div>
              <small>
                {place?.hub_locked
                  ? "This hub is linked to transport routes and can’t be changed here."
                  : "The planning hub is the town where travelers arrive."}
              </small>
              <div className="cover-field">
                {photo}
                <div>
                  <label>
                    Cover photo <small>(optional)</small>
                    <span className="photo-picker">
                      {reading ? "Loading…" : hasPhoto ? "Change photo" : "Choose photo"}
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        disabled={reading}
                        onChange={(event) => {
                          const file = event.target.files?.[0];
                          event.target.value = "";
                          selectCover(file);
                        }}
                      />
                    </span>
                  </label>
                  <small>JPEG, PNG or WebP · up to 5 MB and 20 MP</small>
                  {hasPhoto && (
                    <button
                      className="link"
                      type="button"
                      disabled={reading}
                      onClick={() => setCover(null)}
                    >
                      Use default photo
                    </button>
                  )}
                </div>
              </div>
              <fieldset>
                <legend>Interests</legend>
                <div className="interest-options">
                  {interests.map((tag) => (
                    <label key={tag}>
                      <input
                        type="checkbox"
                        name="tags"
                        value={tag}
                        checked={fields.tags.includes(tag)}
                        onChange={(event) =>
                          setFields({
                            ...fields,
                            tags: event.target.checked
                              ? [...fields.tags, tag]
                              : fields.tags.filter((t) => t !== tag),
                          })
                        }
                      />
                      {label(tag)}
                    </label>
                  ))}
                </div>
              </fieldset>
            </fieldset>
            <fieldset className="place-fields" disabled={busy}>
              <legend>Travel information</legend>
              <label>
                Description
                <textarea {...field("description")} maxLength={2000} rows={3} />
              </label>
              <label>
                Getting there from Kathmandu
                <textarea {...field("access")} maxLength={1000} rows={3} />
              </label>
              <label>
                Source URL
                <input {...field("source_url")} type="url" maxLength={2083} placeholder="https://" />
              </label>
              <label>
                Date checked
                <input {...field("checked_on")} type="date" />
              </label>
            </fieldset>
            <small>
              {published
                ? "Saving updates the live listing."
                : "Drafts are visible only to admins. Preview the listing before publishing."}
            </small>
          </>
        )}
        <div className="editor-footer">
          {error && (
            <p role="alert" className="alert">
              {error}
            </p>
          )}
          <div className="actions" key={preview ? "review" : "edit"}>
            {confirm || action === "publish" ? (
              <button type="button" className="secondary" disabled={busy} onClick={close}>
                Cancel
              </button>
            ) : preview ? (
              <button
                type="button"
                className="secondary"
                disabled={busy}
                onClick={() => {
                  setError("");
                  setPreview(false);
                }}
              >
                <ArrowLeft /> Back to edit
              </button>
            ) : (
              <button
                className={published ? "primary" : "secondary"}
                value="save"
                disabled={busy || reading}
              >
                {published ? "Save changes" : "Save draft"}
              </button>
            )}
            {!preview && !confirm ? (
              <button
                className={published ? "secondary" : "primary"}
                value="preview"
                disabled={busy || reading}
              >
                <Eye /> {published ? "Preview" : "Preview & publish"}
              </button>
            ) : (
              <button className="primary" disabled={busy} value="confirm">
                {busy
                  ? "Saving…"
                  : action === "archive"
                    ? "Archive"
                    : action === "restore"
                      ? "Restore draft"
                      : published
                        ? "Save changes"
                        : "Publish"}
              </button>
            )}
          </div>
        </div>
      </form>
    </dialog>
  );
}
