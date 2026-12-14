import { useEffect, useEffectEvent, useRef, useState } from "react";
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

export function GoogleButton({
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
      cancelAnimationFrame(frame);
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
