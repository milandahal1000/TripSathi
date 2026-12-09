import { useEffect, useRef, useState } from "react";

let sdk;
function loadGoogle() {
  if (window.google?.accounts?.id) return Promise.resolve(window.google.accounts.id);
  if (!sdk) {
    sdk = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://accounts.google.com/gsi/client";
      script.async = true;
      script.onload = () => resolve(window.google.accounts.id);
      script.onerror = () => {
        sdk = undefined;
        script.remove();
        reject(new Error("Google sign-in could not load. Use email or phone, or reopen this dialog to retry."));
      };
      document.head.append(script);
    });
  }
  return sdk;
}

export default function GoogleSignIn({ clientId, onCredential }) {
  const container = useRef(null);
  const callback = useRef(onCredential);
  const [error, setError] = useState("");
  useEffect(() => { callback.current = onCredential; }, [onCredential]);
  useEffect(() => {
    let active = true;
    loadGoogle().then((id) => {
      if (!active) return;
      id.initialize({
        client_id: clientId,
        callback: ({ credential }) => { if (active) callback.current(credential); },
      });
      id.renderButton(container.current, { type: "standard", size: "large", text: "continue_with" });
    }).catch((cause) => { if (active) setError(cause.message); });
    return () => { active = false; };
  }, [clientId]);
  return <>{error && <p role="alert" className="auth-error">{error}</p>}<div ref={container} /></>;
}
