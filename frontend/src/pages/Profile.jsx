import { useEffect, useRef, useState } from "react";

import AccountAvatar from "../components/AccountAvatar.jsx";
import Brand from "../components/Brand.jsx";
import PreferenceFields from "../components/PreferenceFields.jsx";
import { changePassword, updatePreferences, updateProfile } from "../services/auth.js";
import { newPasswordPattern, passwordHint } from "../services/passwordRules.js";
import { readPreferences } from "../services/preferences.js";

const sections = ["Personal info", "Travel preferences", "Password & security"];

function PersonalFields({ user }) {
  const [email, setEmail] = useState(user.email ?? "");
  const [phone, setPhone] = useState(user.phone_number ?? "");
  const contactChanged = email.trim().toLowerCase() !== (user.email ?? "") ||
    phone.trim() !== (user.phone_number ?? "");
  return <>
    <p>Keep at least one email address or phone number for signing in.</p>
    <label>Full name<input name="display_name" autoComplete="name" required maxLength={120} defaultValue={user.display_name} /></label>
    <div className="personal-contacts">
      <label>Email address<input type="email" autoComplete="email" name="email" maxLength={320}
        value={email} onChange={(e) => setEmail(e.target.value)} readOnly={user.google_linked} required={!phone.trim()} /></label>
      <label>Phone number<input type="tel" autoComplete="tel" name="phone_number" placeholder="+9779812345678"
        pattern="\+[1-9][0-9]{7,14}" title="Include + and the country code, without spaces."
        value={phone} onChange={(e) => setPhone(e.target.value)} readOnly={!user.has_password} required={!email.trim()} /></label>
    </div>
    {user.google_linked && <p>Your email is linked to Google. { !user.has_password && "You sign in through Google."}</p>}
    {contactChanged && <label>Current password<input type="password" name="current_password" autoComplete="current-password" required /></label>}
  </>;
}

function PasswordFields() {
  return <>
    <p>Changing your password signs you out on every device.</p>
    <label>Current password<input type="password" name="current_password" required autoComplete="current-password" /></label>
    <label>New password<input type="password" name="password" autoComplete="new-password"
      pattern={newPasswordPattern} title={passwordHint} aria-describedby="password-hint" required /></label>
    <p id="password-hint">{passwordHint}</p>
    <label>Confirm new password<input type="password" name="confirm" required autoComplete="new-password" /></label>
  </>;
}

export default function Profile({ session, onSaved, onPasswordChanged, onSignOut }) {
  const { token, user } = session;
  const [busy, setBusy] = useState("");
  const [feedback, setFeedback] = useState(null);
  const title = useRef(null);
  useEffect(() => { title.current.focus(); }, []);

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const section = form.id;
    const fields = Object.fromEntries(new FormData(form));
    setFeedback(null);
    setBusy(section);
    try {
      if (section === "security") {
        if (fields.password !== fields.confirm) throw new Error("The new passwords do not match.");
        await changePassword(token, { current_password: fields.current_password, password: fields.password });
        onPasswordChanged();
        return;
      }
      if (section === "personal") {
        onSaved(await updateProfile(token, {
          ...fields, email: fields.email.trim() || null, phone_number: fields.phone_number.trim() || null,
        }));
        setFeedback({ section, message: "Personal info saved." });
      } else {
        const clear = event.nativeEvent.submitter?.value === "clear";
        onSaved(await updatePreferences(token, clear ? null : readPreferences(form)));
        setFeedback({ section, message: clear ? "Travel preferences cleared." : "Travel preferences saved." });
      }
    } catch (error) {
      setFeedback({ section, error: true, message: error.message });
    } finally {
      setBusy("");
    }
  }

  const cards = [
    ["personal", "Save personal info", <PersonalFields key={JSON.stringify([user.display_name, user.email, user.phone_number])} user={user} />],
    ["travel", "Save preferences", <>
      <p>Start each new recommendation search with these details. You can adjust them for any trip.</p>
      <PreferenceFields key={JSON.stringify(user.travel_preferences)} defaults={user.travel_preferences} />
    </>],
    ["security", user.has_password && "Change password", user.has_password
      ? <PasswordFields /> : <p>Use your Google account to manage your password.</p>],
  ];

  return <div className="app-shell">
    <header className="site-header"><div className="header-inner">
      <Brand />
      <nav className="main-nav" aria-label="Main navigation">
        <a href="#home">Home</a><a href="#destinations">Explore destinations</a>
        <a href="#recommendations">Recommendations</a>
      </nav>
      <div className="header-account">
        <a className="header-auth-action" href="#my-trips">My trips</a>
        <button className="header-auth-action" onClick={onSignOut}>Sign out</button>
      </div>
    </div></header>
    <main className="profile-main">
      <section className="identity panel">
        <AccountAvatar name={user.display_name} />
        <div className="identity-info">
          <h1 ref={title} tabIndex={-1}>{user.display_name}</h1>
          <span className="role-badge">{user.role === "admin" ? "Administrator" : "Traveler"}</span>
          <p>{user.email || user.phone_number}</p>
          {user.created_at && <p>Member since {new Date(user.created_at).toLocaleDateString("en", { month: "long", year: "numeric" })}</p>}
        </div>
        <div className="account-actions">
          {user.role === "admin" && <a href="#admin">Admin workspace ↗</a>}
          <a className="primary-action" href="#recommendations">Find destinations</a>
        </div>
      </section>
      <div className="profile-layout">
        <nav className="profile-menu panel" aria-label="Settings sections">
          <h2>Profile &amp; settings</h2>
          {cards.map(([id], index) => <button type="button" key={id}
            onClick={() => document.getElementById(id).querySelector("h2").focus()}>{sections[index]} <span aria-hidden="true">↓</span></button>)}
        </nav>
        <div className="settings-stack">
          {cards.map(([id, action, fields], index) => <form key={id} id={id} className="catalog-filters settings-form"
            aria-label={sections[index]} onSubmit={submit} onChange={() => { if (feedback?.section === id) setFeedback(null); }}>
            <h2 tabIndex={-1}>{sections[index]}</h2>
            <fieldset disabled={Boolean(busy)}>
              {fields}
              {action && <div className="account-actions">
                <button className="primary-action">{busy === id ? "Saving…" : action}</button>
                {id === "travel" && user.travel_preferences && <button value="clear" formNoValidate>Clear preferences</button>}
              </div>}
            </fieldset>
            {feedback?.section === id && <p className={feedback.error ? "auth-error" : "auth-notice"}
              role={feedback.error ? "alert" : "status"}>{feedback.message}</p>}
          </form>)}
        </div>
      </div>
    </main>
  </div>;
}
