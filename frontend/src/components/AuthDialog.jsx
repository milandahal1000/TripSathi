import { useEffect, useRef, useState } from "react";

import {
  getCurrentUser,
  googleLogin,
  loginAccount,
  registerAccount,
} from "../services/auth.js";

import GoogleSignIn from "./GoogleSignIn.jsx";

const passwordHint = "Use 8–128 characters with at least one uppercase letter, one number, and one special character (such as ! or #).";
const newPasswordPattern = String.raw`(?=[\s\S]*\p{Lu})(?=[\s\S]*\p{Nd})(?=[\s\S]*[\p{P}\p{S}])[\s\S]{8,128}`;

export default function AuthDialog({ onAuthenticated, onClose }) {
  const [mode, setMode] = useState("login");
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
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

  async function authenticate(credential) {
    if (submittingRef.current) return;
    setError("");
    setNotice("");
    submittingRef.current = true;
    setSubmitting(true);
    try {
      if (!credential && mode === "register") {
        await registerAccount({
          display_name: displayName.trim(), password,
          ...(email.trim() && { email: email.trim() }),
          ...(phone.trim() && { phone_number: phone.trim() }),
        });
        setEmail(email.trim() || phone.trim());
        setMode("login");
        setPassword("");
        setNotice("Account created. Sign in with your new details.");
        return;
      }

      const credentials = credential
        ? await googleLogin(credential)
        : await loginAccount({ identifier: email.trim(), password });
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
              'a[href], button:not([disabled]), input:not([disabled]), iframe',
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
            ? "Create an account to get started with TripSathi."
            : "Sign in to continue to TripSathi."}
        </p>

        {notice && <p className="auth-notice" role="status">{notice}</p>}
        {error && <p className="auth-error" role="alert">{error}</p>}

        <form className="auth-form" onSubmit={(event) => { event.preventDefault(); authenticate(); }}>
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
            {registering ? "Email address" : "Email or phone number"}
            <input
              autoComplete={registering ? "email" : "username"}
              maxLength={320}
              onChange={(event) => setEmail(event.target.value)}
              required={!registering || !phone.trim()}
              type={registering ? "email" : "text"}
              value={email}
            />
          </label>
          {registering && <label>
            Phone number
            <input type="tel" autoComplete="tel" value={phone} required={!email.trim()}
              pattern="[+][1-9][0-9]{7,14}" placeholder="+977…"
              onChange={(event) => setPhone(event.target.value)} />
            <span className="auth-field-hint">Enter an email, an international phone number, or both.</span>
          </label>}
          <div className="auth-field-group">
            <label>
              Password
              <input
                aria-describedby={registering ? "password-hint" : undefined}
                autoComplete={registering ? "new-password" : "current-password"}
                pattern={registering ? newPasswordPattern : String.raw`[\s\S]{1,128}`}
                title={registering ? passwordHint : undefined}
                onChange={(event) => setPassword(event.target.value)}
                required
                type="password"
                value={password}
              />
            </label>
            {registering && (
              <span className="auth-field-hint" id="password-hint">
                {passwordHint}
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

        {import.meta.env.VITE_GOOGLE_CLIENT_ID &&
          <GoogleSignIn clientId={import.meta.env.VITE_GOOGLE_CLIENT_ID} onCredential={authenticate} />}
        <p className="auth-switch">
          {registering ? "Already have an account?" : "New to TripSathi?"}{" "}
          <button
            disabled={submitting}
            onClick={() => {
              setMode(registering ? "login" : "register");
              setPassword("");
              if (registering && !email.trim() && phone.trim()) setEmail(phone.trim());
              if (!registering && email.startsWith("+")) { setPhone(email); setEmail(""); }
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
