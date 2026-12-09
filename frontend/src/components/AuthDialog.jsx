import { useEffect, useRef, useState } from "react";

import {
  getCurrentUser,
  loginAccount,
  registerAccount,
} from "../services/auth.js";

export default function AuthDialog({ onAuthenticated, onClose }) {
  const [mode, setMode] = useState("login");
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const submittingRef = useRef(false);
  const closeRef = useRef(onClose);
  const dialogRef = useRef(null);
  closeRef.current = onClose;

  useEffect(() => {
    const previousFocus = document.activeElement;
    dialogRef.current?.querySelector("input")?.focus();
    function handleEscape(event) {
      if (event.key === "Escape" && !submittingRef.current) closeRef.current();
    }
    window.addEventListener("keydown", handleEscape);
    return () => {
      window.removeEventListener("keydown", handleEscape);
      if (previousFocus instanceof HTMLElement) previousFocus.focus();
    };
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    submittingRef.current = true;
    setSubmitting(true);
    try {
      if (mode === "register") {
        await registerAccount({ display_name: displayName.trim(), email, password });
        setMode("login");
        setPassword("");
        setNotice("Account created. Sign in with your new details.");
        return;
      }

      const credentials = await loginAccount({ email, password });
      if (!credentials?.access_token) {
        throw new Error("The account service did not return a sign-in token.");
      }
      const user = await getCurrentUser(credentials.access_token);
      onAuthenticated({ token: credentials.access_token, user });
      onClose();
    } catch (requestError) {
      setError(requestError.message || "Unable to complete that request.");
    } finally {
      submittingRef.current = false;
      setSubmitting(false);
    }
  }

  const registering = mode === "register";

  return (
    <div
      className="auth-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !submitting) onClose();
      }}
    >
      <section
        aria-labelledby="auth-title"
        aria-modal="true"
        className="auth-dialog"
        ref={dialogRef}
        onKeyDown={(event) => {
          if (event.key === "Tab") {
            const controls = event.currentTarget.querySelectorAll(
              'a[href], button:not([disabled]), input:not([disabled])',
            );
            const first = controls[0];
            const last = controls[controls.length - 1];
            if (event.shiftKey && document.activeElement === first) {
              event.preventDefault();
              last?.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
              event.preventDefault();
              first?.focus();
            }
          }
        }}
        role="dialog"
      >
        <button
          aria-label="Close account dialog"
          className="auth-close"
          disabled={submitting}
          onClick={onClose}
          type="button"
        >
          ×
        </button>
        <p className="eyebrow">Your TripSathi account</p>
        <h2 id="auth-title">{registering ? "Create your account." : "Welcome back."}</h2>
        <p className="auth-intro">
          {registering
            ? "Save your trips and keep your planning together."
            : "Sign in to continue planning your journey."}
        </p>

        {notice && <p className="auth-notice" role="status">{notice}</p>}
        {error && <p className="auth-error" role="alert">{error}</p>}

        <form className="auth-form" onSubmit={submit}>
          {registering && (
            <label>
              Name
              <input
                autoComplete="name"
                maxLength={120}
                onChange={(event) => setDisplayName(event.target.value)}
                required
                value={displayName}
              />
            </label>
          )}
          <label>
            Email address
            <input
              autoComplete="email"
              maxLength={320}
              onChange={(event) => setEmail(event.target.value)}
              required
              type="email"
              value={email}
            />
          </label>
          <div className="auth-field-group">
            <label>
              Password
              <input
                aria-describedby={registering ? "password-hint" : undefined}
                autoComplete={registering ? "new-password" : "current-password"}
                maxLength={128}
                minLength={registering ? 12 : undefined}
                onChange={(event) => setPassword(event.target.value)}
                required
                type="password"
                value={password}
              />
            </label>
            {registering && (
              <span className="auth-field-hint" id="password-hint">
                At least 12 characters.
              </span>
            )}
          </div>
          <button className="primary-action auth-submit" disabled={submitting} type="submit">
            {submitting
              ? "Please wait…"
              : registering
                ? "Create account"
                : "Sign in"}
          </button>
        </form>

        <p className="auth-switch">
          {registering ? "Already have an account?" : "New to TripSathi?"}{" "}
          <button
            disabled={submitting}
            onClick={() => {
              setMode(registering ? "login" : "register");
              setError("");
              setNotice("");
            }}
            type="button"
          >
            {registering ? "Sign in" : "Create an account"}
          </button>
        </p>
      </section>
    </div>
  );
}
