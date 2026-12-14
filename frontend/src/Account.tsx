import { useEffect, useEffectEvent, useRef, useState, type FormEvent } from "react";
import { ChevronDown, Eye, EyeOff, LogOut, UserRound, X } from "lucide-react";
import { api } from "./api";
import "./account.css";

type User = { name: string; email: string; google: boolean };
type Session = { user: User | null; google_enabled: boolean; google_origin: string };
type Mode = "login" | "register" | "account";

function post<T>(path: string, body: object = {}) {
  return api<T>("auth/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-TripSathi": "1" },
    body: JSON.stringify(body),
  });
}

type Google = {
  initialize(options: {
    client_id: string;
    nonce: string;
    callback: (result: { credential: string }) => void;
  }): void;
  renderButton(element: HTMLElement, options: Record<string, string | number>): void;
};

let googleScript: Promise<Google> | undefined;
let googleReady: Promise<Google> | undefined;
let receiveCredential: ((token: string) => void) | undefined;

function loadGoogle() {
  return (googleScript ??= new Promise<Google>((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client?hl=en";
    script.async = true;
    script.onload = () => {
      const sdk = (window as Window & { google?: { accounts: { id: Google } } }).google?.accounts.id;
      if (sdk) resolve(sdk);
      else reject();
    };
    script.onerror = () => reject();
    document.head.append(script);
  }).catch((error) => {
    googleScript = undefined;
    throw error;
  }));
}

function initializeGoogle() {
  return (googleReady ??= Promise.all([
    loadGoogle(),
    post<{ client_id: string; nonce: string }>("google/start"),
  ])
    .then(([sdk, config]) => {
      sdk.initialize({ ...config, callback: ({ credential }) => receiveCredential?.(credential) });
      return sdk;
    })
    .catch((error) => {
      googleReady = undefined;
      throw error;
    }));
}

function GoogleButton({
  origin,
  onCredential,
}: {
  origin: string;
  onCredential: (token: string) => void;
}) {
  const target = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [attempt, setAttempt] = useState(0);
  const elsewhere = origin && origin !== location.origin;
  const submit = useEffectEvent(onCredential);

  useEffect(() => {
    const element = target.current;
    if (!element) return;
    let active = true;
    let observer: ResizeObserver | undefined;
    initializeGoogle()
      .then((sdk) => {
        if (!active) return;
        receiveCredential = (token) => submit(token);
        let width = 0;
        observer = new ResizeObserver(() => {
          const next = Math.min(400, element.clientWidth);
          if (!next || next === width) return;
          width = next;
          element.replaceChildren();
          sdk.renderButton(element, {
            type: "standard",
            theme: "outline",
            size: "large",
            shape: "pill",
            text: "continue_with",
            locale: "en",
            width,
          });
        });
        observer.observe(element);
        setStatus("ready");
      })
      .catch(() => {
        if (active) setStatus("error");
      });
    return () => {
      active = false;
      receiveCredential = undefined;
      observer?.disconnect();
      element.replaceChildren();
    };
  }, [attempt, elsewhere]);

  if (elsewhere) {
    return (
      <a className="secondary" href={origin + "/?signin"} target="_blank" rel="noopener noreferrer">
        Open {new URL(origin).host} for Google sign-in
      </a>
    );
  }
  return (
    <div className="google-button">
      <div ref={target} />
      {status === "loading" && <small role="status">Loading Google sign-in…</small>}
      {status === "error" && (
        <button
          type="button"
          className="link"
          onClick={() => {
            setStatus("loading");
            setAttempt(attempt + 1);
          }}
        >
          Google couldn’t load. Try again
        </button>
      )}
    </div>
  );
}

export function Account() {
  const dialog = useRef<HTMLDialogElement>(null);
  const [session, setSession] = useState<Session>({
    user: null,
    google_enabled: false,
    google_origin: "",
  });
  const revision = useRef(0);
  const [mode, setMode] = useState<Mode | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [visible, setVisible] = useState(false);
  const user = session.user;
  const register = mode === "register";
  const title = user ? "Your account" : register ? "Create an account" : "Sign in to TripSathi";

  useEffect(() => {
    function refresh() {
      const sequence = ++revision.current;
      api<Session>("auth/session")
        .then((data) => {
          if (revision.current === sequence) setSession(data);
        })
        .catch(() => {
          if (revision.current === sequence)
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
    return () => {
      revision.current++;
      document.removeEventListener("visibilitychange", restore);
    };
  }, []);

  function show(next: Mode | null) {
    setError("");
    setVisible(false);
    setMode(next);
  }

  useEffect(() => {
    if (mode) dialog.current?.showModal();
    else dialog.current?.close();
  }, [mode]);

  async function authenticate(path: string, values?: object) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const result = await post<User>(path, values);
      const next = path === "logout" ? null : result;
      revision.current++;
      setSession((previous) => ({ ...previous, user: next }));
      if (mode !== "account" || !next) show(null);
    } catch (err) {
      setError((err as Error).message);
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

  const google = session.google_enabled && !user?.google && (
    <GoogleButton
      origin={session.google_origin}
      onCredential={(credential) => void authenticate("google", { credential, link: !!user })}
    />
  );

  return (
    <>
      {user ? (
        <button
          className="account-trigger"
          aria-label={"Your account, " + user.name}
          onClick={() => show("account")}
        >
          <span>{user.name.charAt(0).toUpperCase()}</span>
          <b>{user.name.split(/\s/)[0]}</b>
          <ChevronDown />
        </button>
      ) : (
        <>
          <button className="account-trigger" onClick={() => show("login")}>
            <UserRound /> Sign in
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
              <h2 id="account-title">{title}</h2>
              {user ? (
                <>
                  <div className="account-identity">
                    <strong>{user.name}</strong>
                    <p>{user.email}</p>
                  </div>
                  {user.google && <p>Google is connected.</p>}
                  {google && (
                    <>
                      <p>Connect Google to sign in with the same email next time.</p>
                      {google}
                    </>
                  )}
                  <button
                    className="secondary"
                    disabled={busy}
                    onClick={() => void authenticate("logout")}
                  >
                    <LogOut /> Sign out
                  </button>
                </>
              ) : (
                <>
                  {google && (
                    <>
                      {google}
                      <div className="or">or use email</div>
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
                          minLength={register ? 12 : undefined}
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
                      {register && <small>Use at least 12 characters.</small>}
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
              {!user && (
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
