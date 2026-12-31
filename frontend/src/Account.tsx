import { useEffect, useImperativeHandle, type Ref, useRef, useState, type FormEvent } from "react";
import { ChevronDown, Eye, EyeOff, UserRound, X } from "lucide-react";
import { api, label, postAuth } from "./api";
import { GoogleButton } from "./GoogleButton";
import { rememberPlan } from "./planRequest";
import { accountRole, Profile, type User, type Session } from "./Profile";
import { newPasswordRules, passwordHint } from "./password";
import type { AfterLogin, SignIn } from "./TripAccount";
import "./account.css";

type Mode = "login" | "register" | "account" | "deleted";

export type Access = ReturnType<typeof accountRole> | "error";

export function Account({
  onAccess,
  onUser,
  login,
}: {
  onAccess?: (role: Access) => void;
  onUser: (email: string | null) => void;
  login: Ref<SignIn>;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [session, setSession] = useState<Session>();
  const [afterLogin, setAfterLogin] = useState<AfterLogin>();
  const revision = useRef(0);
  const [mode, setMode] = useState<Mode | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [visible, setVisible] = useState(false);
  const user = session?.user;
  const register = mode === "register";
  const title = register ? "Create an account" : "Sign in to TripSathi";

  useEffect(() => {
    function refresh() {
      const sequence = ++revision.current;
      api<Session>("auth/session")
        .then((data) => {
          if (revision.current !== sequence) return;
          setSession(data);
          onUser(data.user?.email ?? null);
          onAccess?.(accountRole(data.user));
        })
        .catch(() => {
          if (revision.current !== sequence) return;
          setSession(undefined);
          onUser(null);
          onAccess?.("error");
          setError("Can’t reach accounts right now. Please try again.");
        });
    }
    refresh();
    if (new URLSearchParams(location.search).has("signin")) {
      history.replaceState(null, "", location.pathname + location.hash);
      setMode("login");
    }
    function restore() {
      if (document.visibilityState === "visible") refresh();
    }
    document.addEventListener("visibilitychange", restore);
    window.addEventListener("tripsathi:access-denied", refresh);
    return () => {
      revision.current++;
      document.removeEventListener("visibilitychange", restore);
      window.removeEventListener("tripsathi:access-denied", refresh);
    };
  }, [onAccess, onUser]);

  function show(next: Mode | null) {
    setError("");
    setVisible(false);
    if (!next) setAfterLogin(undefined);
    setMode(next);
  }

  useImperativeHandle(login, () => (after) => {
    setAfterLogin(() => after);
    show("login");
  });

  useEffect(() => {
    if (mode) {
      dialog.current?.showModal();
      dialog.current?.querySelector(".account-body")?.scrollTo(0, 0);
    } else dialog.current?.close();
  }, [mode]);

  async function authenticate(path: string, values?: object) {
    if (busy) return false;
    setBusy(true);
    setError("");
    try {
      let next: User | null = null;
      if (path === "logout" || path === "delete") {
        await postAuth(path, values);
        rememberPlan();
      } else next = await postAuth<User>(path, values);
      revision.current++;
      setSession((previous) => ({
        google_enabled: previous?.google_enabled ?? false,
        google_origin: previous?.google_origin ?? "",
        user: next,
      }));
      onUser(next?.email ?? null);
      onAccess?.(accountRole(next));
      if (next && (mode === "login" || mode === "register")) afterLogin?.();
      if (path === "delete") show("deleted");
      else if (mode !== "account" || !next) show(null);
      return true;
    } catch (err) {
      setError((err as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const password = form.get("password");
    if (register && password !== form.get("confirm")) {
      setError("The passwords don’t match. Please re-enter them.");
      return;
    }
    void authenticate(register ? "register" : "login", {
      email: form.get("email"),
      password,
      name: register ? form.get("name") : undefined,
    });
  }

  return (
    <>
      {user ? (
        <button
          className="account-trigger"
          aria-label={`Your account, ${user.name}, ${label(accountRole(user))}`}
          onClick={() => show("account")}
        >
          <span className="account-avatar">{user.name.charAt(0).toUpperCase()}</span>
          <span className="account-label">
            <b>{user.name.split(/\s/)[0]}</b>
            <small>{label(accountRole(user))}</small>
          </span>
          <ChevronDown />
        </button>
      ) : (
        <>
          <button className="account-trigger" aria-haspopup="dialog" onClick={() => show("login")}>
            <UserRound />
            <span className="account-label">
              Sign in
              {session && <small>Guest</small>}
            </span>
          </button>
          <button className="primary join" onClick={() => show("register")}>
            Register
          </button>
        </>
      )}
      <dialog
        ref={dialog}
        className="account"
        aria-labelledby="account-title"
        onCancel={(event) => {
          event.preventDefault();
          if (!busy) show(null);
        }}
      >
        {mode && (
          <>
            <div className="account-cover">
              <button disabled={busy} aria-label="Close" onClick={() => show(null)}>
                <X />
              </button>
            </div>
            <div className="account-body" aria-busy={busy}>
              {session && user ? (
                <Profile
                  close={() => show(null)}
                  user={user}
                  session={session}
                  busy={busy}
                  submit={authenticate}
                  setError={setError}
                />
              ) : mode === "deleted" ? (
                <>
                  <h2 id="account-title">Account deleted</h2>
                  <p role="status">
                    Your TripSathi profile was removed and all devices were signed out.
                  </p>
                  <button className="primary" onClick={() => show(null)}>
                    Done
                  </button>
                </>
              ) : (
                <>
                  <h2 id="account-title">{title}</h2>
                  {afterLogin && (
                    <p className="account-identity">Your plan will be saved after sign-in.</p>
                  )}
                  {session && (
                    <>
                      <GoogleButton
                        enabled={session.google_enabled}
                        origin={session.google_origin}
                        text={register ? "signup_with" : "signin_with"}
                        onCredential={(credential) => void authenticate("google", { credential })}
                      />
                      <div className="or">{session.google_enabled ? "or use email" : "Use email instead"}</div>
                    </>
                  )}
                  <form key={mode} onSubmit={submit}>
                    {register && (
                      <label>
                        Full name
                        <input
                          name="name"
                          autoComplete="name"
                          required
                          maxLength={80}
                          pattern=".*\S.*"
                        />
                      </label>
                    )}
                    <label>
                      Email address
                      <input name="email" type="email" autoComplete="email" required maxLength={254} />
                    </label>
                    <label>
                      Password
                      <span className="password-field">
                        <input
                          name="password"
                          type={visible ? "text" : "password"}
                          required
                          autoComplete={register ? "new-password" : "current-password"}
                          {...(register ? newPasswordRules : {})}
                          maxLength={128}
                        />
                        <button
                          type="button"
                          aria-label={visible ? "Hide password" : "Show password"}
                          onClick={() => setVisible(!visible)}
                        >
                          {visible ? <EyeOff /> : <Eye />}
                        </button>
                      </span>
                      {register && <small id="password-hint">{passwordHint}</small>}
                    </label>
                    {register && (
                      <label>
                        Confirm password
                        <input
                          name="confirm"
                          type={visible ? "text" : "password"}
                          required
                          autoComplete="new-password"
                          maxLength={128}
                        />
                      </label>
                    )}
                    <button className="primary" disabled={busy}>
                      {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
                    </button>
                  </form>
                </>
              )}
              {error && (
                <p className="alert" role="alert">
                  {error}
                </p>
              )}
              {!user && mode !== "deleted" && (
                <p className="account-switch">
                  {register ? "Already registered? " : "New to TripSathi? "}
                  <button
                    className="link"
                    disabled={busy}
                    onClick={() => show(register ? "login" : "register")}
                  >
                    {register ? "Sign in" : "Create an account"}
                  </button>
                </p>
              )}
            </div>
          </>
        )}
      </dialog>
    </>
  );
}
