import { useRef, useState, type FormEvent } from "react";
import {
  Bookmark,
  CheckCircle2,
  ChevronRight,
  KeyRound,
  LogOut,
  ShieldCheck,
  Trash2,
  UserRoundPen,
} from "lucide-react";
import { SavedTrips } from "./SavedTrips";
import { GoogleButton } from "./GoogleButton";
import { label } from "./api";
import { newPasswordRules, passwordHint } from "./password";

export type User = {
  name: string;
  email: string;
  google: boolean;
  has_password: boolean;
  role?: "admin" | "traveler";
  is_admin: boolean;
};

// The frontend can deploy before the API starts returning named roles.
export function accountRole(user: User | null) {
  if (!user) return "guest";
  return user.role ?? (user.is_admin ? "admin" : "traveler");
}

export type Session = { user: User | null; google_enabled: boolean; google_origin: string };
type View = "saved" | "account" | "profile" | "password" | "delete";

type Props = {
  close: () => void;
  user: User;
  session: Session;
  busy: boolean;
  setError: (message: string) => void;
  submit: (path: string, values?: object) => Promise<boolean>;
};

export function Profile({ close, user, session, busy, setError, submit }: Props) {
  const [view, setView] = useState<View>("account");
  const [email, setEmail] = useState(user.email);
  const [credential, setCredential] = useState("");
  const [notice, setNotice] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const passwordAction = user.has_password ? "Change password" : "Set password";
  const titles = {
    account: "Your account",
    saved: "Saved trips",
    profile: "Edit profile",
    password: passwordAction,
    delete: "Delete account?",
  };
  const emailChanged = email.trim().toLowerCase() !== user.email;
  const sensitive = view !== "profile" || emailChanged;
  const needsGoogle = sensitive && !user.has_password;

  function open(next: View, message = "") {
    setError("");
    setNotice(message);
    setCredential("");
    setEmail(user.email);
    setView(next);
    heading.current?.focus();
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const proof = needsGoogle ? { credential } : { current_password: fields.get("current_password") };
    if (view === "password" && fields.get("new_password") !== fields.get("confirm")) {
      setError("The new passwords don’t match.");
      return;
    }
    const changes =
      view === "profile"
        ? { name: fields.get("name"), email }
        : view === "password"
          ? { new_password: fields.get("new_password") }
          : { confirm: "delete" };
    const saved = await submit(view, { ...changes, ...proof });
    if (!saved) {
      setCredential("");
      return;
    }
    if (view !== "delete") {
      const message = view === "profile" ? "Profile updated." : "Password saved.";
      open("account", message + (sensitive ? " Other devices have been signed out." : ""));
    }
  }

  return (
    <>
      <h2 id="account-title" tabIndex={-1} ref={heading}>
        {titles[view]}
      </h2>
      {view === "saved" ? (
        <SavedTrips key={user.email} back={() => open("account")} close={close} />
      ) : view === "account" ? (
        <>
          {notice && (
            <p className="profile-notice" role="status">
              <CheckCircle2 />
              {notice}
            </p>
          )}
          <div className="profile-summary">
            <span aria-hidden="true">{user.name.charAt(0).toUpperCase()}</span>
            <div>
              <strong>{user.name}</strong>
              <small className="profile-role">{label(accountRole(user))}</small>
              <p>{user.email}</p>
              {user.google && <small>Google is connected.</small>}
            </div>
          </div>
          {accountRole(user) === "admin" && !location.pathname.startsWith("/admin") && (
            <a className="secondary" href="/admin" target="_blank" rel="noopener">
              <ShieldCheck /> Admin panel
            </a>
          )}
          <div className="profile-options">
            <button disabled={busy} onClick={() => open("saved")}>
              <Bookmark /> Saved trips <ChevronRight />
            </button>
            <button disabled={busy} onClick={() => open("profile")}>
              <UserRoundPen /> Edit profile <ChevronRight />
            </button>
            <button disabled={busy} onClick={() => open("password")}>
              <KeyRound /> {passwordAction} <ChevronRight />
            </button>
          </div>
          {session.google_enabled && !user.google && (
            <>
              <p>Connect Google to sign in with the same email next time.</p>
              <GoogleButton
                origin={session.google_origin}
                onCredential={(token) => void submit("google", { credential: token, link: true })}
              />
            </>
          )}
          <div className="profile-footer">
            <button className="link" disabled={busy} onClick={() => void submit("logout")}>
              <LogOut /> Sign out
            </button>
            <button className="link danger" disabled={busy} onClick={() => open("delete")}>
              <Trash2 /> Delete account
            </button>
          </div>
        </>
      ) : (
        <form key={view} onSubmit={save}>
          {view === "profile" && (
            <>
              <label>
                Full name
                <input
                  name="name"
                  defaultValue={user.name}
                  autoComplete="name"
                  required
                  maxLength={80}
                  pattern=".*\S.*"
                />
              </label>
              <label>
                Email address
                <input
                  name="email"
                  type="email"
                  maxLength={254}
                  autoComplete="email"
                  value={email}
                  required
                  onChange={(event) => setEmail(event.target.value)}
                />
              </label>
              {emailChanged && (
                <p>Your new email will be used for TripSathi. Other devices will be signed out.</p>
              )}
            </>
          )}
          {view === "delete" && (
            <div className="delete-warning">
              <p>
                Delete the TripSathi account for <strong>{user.email}</strong> and sign out on every
                device? Your saved trips will also be deleted. This can’t be undone.
              </p>
              {user.google && <p>Your Google account will stay active.</p>}
            </div>
          )}
          {view === "password" && (
            <>
              <input type="hidden" name="username" autoComplete="username" value={user.email} />
              <p>This changes your TripSathi password and signs out other devices.</p>
            </>
          )}
          {sensitive && user.has_password && (
            <label>
              Current password
              <input
                name="current_password"
                type="password"
                autoComplete="current-password"
                maxLength={128}
                required
              />
            </label>
          )}
          {view === "password" && (
            <>
              <label>
                New password
                <input
                  name="new_password"
                  type="password"
                  autoComplete="new-password"
                  {...newPasswordRules}
                  maxLength={128}
                  required
                />
                <small id="password-hint">{passwordHint}</small>
              </label>
              <label>
                Confirm new password
                <input
                  name="confirm"
                  type="password"
                  autoComplete="new-password"
                  minLength={newPasswordRules.minLength}
                  maxLength={128}
                  required
                />
              </label>
            </>
          )}
          {needsGoogle &&
            (credential ? (
              <p className="profile-notice" role="status">
                <CheckCircle2 />
                Google account selected. Confirm below.
              </p>
            ) : session.google_enabled ? (
              <>
                <p>Confirm your identity with your connected Google account.</p>
                <GoogleButton origin={session.google_origin} onCredential={setCredential} />
              </>
            ) : (
              <p role="alert">Google verification is unavailable. Please try again later.</p>
            ))}
          <div className="profile-actions">
            <button type="button" className="secondary" disabled={busy} onClick={() => open("account")}>
              Cancel
            </button>
            <button
              className={view === "delete" ? "primary destructive" : "primary"}
              disabled={busy || (needsGoogle && !credential)}
            >
              {busy
                ? "Please wait…"
                : view === "delete"
                  ? "Delete my account"
                  : view === "password"
                    ? "Save password"
                    : "Save changes"}
            </button>
          </div>
        </form>
      )}
    </>
  );
}
