import { useEffect, useEffectEvent, useId, useRef, useState } from "react";
import { postAuth } from "./api";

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
    postAuth<{ client_id: string; nonce: string }>("google/start"),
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

const labels = {
  signin_with: "Sign in with Google",
  signup_with: "Sign up with Google",
  continue_with: "Continue with Google",
};

export function GoogleButton({
  enabled = true,
  text = "continue_with",
  origin,
  onCredential,
}: {
  enabled?: boolean;
  text?: keyof typeof labels;
  origin: string;
  onCredential: (token: string) => void;
}) {
  const target = useRef<HTMLDivElement>(null);
  const hint = useId();
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [attempt, setAttempt] = useState(0);
  const elsewhere = enabled && !!origin && origin !== location.origin;
  const submit = useEffectEvent(onCredential);

  useEffect(() => {
    const element = target.current;
    if (!element || !enabled) return;
    setStatus("loading");
    let active = true;
    let frame = 0;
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
          cancelAnimationFrame(frame);
          frame = requestAnimationFrame(() => {
            element.replaceChildren();
            try {
              sdk.renderButton(element, {
                type: "standard",
                theme: "outline",
                size: "large",
                shape: "pill",
                text,
                locale: "en",
                width,
              });
              setStatus("ready");
            } catch {
              setStatus("error");
            }
          });
        });
        observer.observe(element);
      })
      .catch(() => {
        if (active) setStatus("error");
      });
    return () => {
      active = false;
      receiveCredential = undefined;
      observer?.disconnect();
      cancelAnimationFrame(frame);
      element.replaceChildren();
    };
  }, [attempt, elsewhere, enabled, text]);

  if (elsewhere) {
    return (
      <a className="secondary" href={origin + "/?signin"} target="_blank" rel="noopener noreferrer">
        Open {new URL(origin).host} for Google sign-in
      </a>
    );
  }
  return (
    <div className="google-button">
      {enabled && <div className="google-target" ref={target} />}
      {(!enabled || status !== "ready") && (
        <>
          <button type="button" className="google-placeholder" disabled aria-describedby={hint}>
            <img src="/google-g.png" alt="" width="20" />
            {labels[text]}
          </button>
          <small id={hint} role="status">
            {!enabled ? (
              "Google sign-in is currently unavailable."
            ) : status === "error" ? (
              <>
                Google couldn’t load.{" "}
                <button type="button" className="link" onClick={() => setAttempt(attempt + 1)}>
                  Try again
                </button>
              </>
            ) : (
              "Loading Google sign-in…"
            )}
          </small>
        </>
      )}
    </div>
  );
}
