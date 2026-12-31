import { useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, type Estimate } from "./api";
import { TripAccount } from "./TripAccount";

export type Saved = {
  version: string;
  saved_at: string;
  destination: string;
  destination_id: string;
  days: number;
  party_size: number;
  summary: Estimate;
};

export function useSavedTrips() {
  const { email } = useContext(TripAccount);
  const updates = useRef<BroadcastChannel | null>(null);
  const [state, setState] = useState<{ owner: string; data?: Saved[]; error?: string }>();
  const [revision, setRevision] = useState(0);
  const retry = useCallback(() => setRevision((n) => n + 1), []);

  useEffect(() => {
    if (!email) {
      setState(undefined);
      return;
    }
    let active = true;
    api<Saved[]>("auth/trips").then(
      (data) => { if (active) setState({ owner: email, data }); },
      (e: Error) => { if (active) setState({ owner: email, error: e.message }); },
    );
    return () => { active = false; };
  }, [email, revision]);

  useEffect(() => {
    if (!email) return;
    if ("BroadcastChannel" in window) {
      updates.current = new BroadcastChannel("tripsathi:saved-trips");
      updates.current.onmessage = retry;
    }
    window.addEventListener("focus", retry);
    window.addEventListener("pageshow", retry);
    return () => {
      updates.current?.close();
      updates.current = null;
      window.removeEventListener("focus", retry);
      window.removeEventListener("pageshow", retry);
    };
  }, [email, retry]);

  function changed() {
    retry();
    // Send only an invalidation signal. Each tab checks its own authenticated list.
    updates.current?.postMessage("refresh");
  }

  const current = state?.owner === email ? state : undefined;
  return { data: current?.data, error: current?.error, retry, changed };
}
