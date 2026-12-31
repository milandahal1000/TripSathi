import { useEffect, useState } from "react";

export function label(tag: string) {
  return tag === "food" ? "Local food" : tag[0].toUpperCase() + tag.slice(1);
}

export type Destination = {
  id: string;
  name: string;
  district: string;
  hub: string;
  has_cover: boolean;
  planning_available: boolean;
  tags: string[];
  description: string;
  source_url: string;
  access: string;
};

export type Simulation = {
  low: number;
  high: number;
  capacity: number | null;
  unit: string;
  rate_assumed: boolean;
  capacity_assumed: boolean;
};

export type Price = {
  simulation?: Simulation;
  id: string;
  name?: string;
  mode?: string;
  route?: string;
  minutes?: number | null;
  travel_time?: string | null;
  charge_unit: string;
  low: number | null;
  high: number | null;
  evidence: string;
  visitor_category: string | null;
  notes: string;
  source_url: string;
  checked_on: string;
};

export type Details = Destination & {
  planning_note: string | null;
  activities: Price[];
  transport: Price[];
  stays_and_meals: Price[];
  nearby_places: {
    id: string;
    name: string;
    access: string;
    travel_or_visit_time: string | null;
    source_url: string;
  }[];
};

export type Trip = {
  origin: string;
  days: string;
  party_size: string;
  budget_npr: string;
  interests: string[];
  preferences: string;
};

export type Result = {
  interests: string[];
  version?: string;
  outbound?: "default" | "private_car";
  origin: string;
  days: number;
  party_size: number;
  budget_npr: number;
  destination: string | null;
  destination_id: string | null;
  available_ids: string[];
  rankings?: Rankings;
  estimates?: Record<string, Estimate>;
  plan?: Plan;
  entry_id?: string | null;
  stops?: StopEdit[];
  early_buses?: boolean;
  warning: string | null;
};

// The free hosted API can take about a minute to wake after inactivity.
export const apiTimeout = import.meta.env.PROD ? 90000 : 10000;

class ApiError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message);
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch("/api/" + path, {
    signal: AbortSignal.timeout(apiTimeout),
    ...init,
  }).catch(() => null);
  const data = await response?.json().catch(() => null);
  if (
    (path.startsWith("auth/admin/") && (response?.status === 401 || response?.status === 403)) ||
    (path.startsWith("auth/trips") && response?.status === 401)
  ) {
    window.dispatchEvent(new Event("tripsathi:access-denied"));
  }
  if (!response?.ok || !data) {
    throw new ApiError(
      typeof data?.detail === "string"
        ? data.detail
        : "Couldn’t reach TripSathi. Check the connection and try again.",
      response?.status,
    );
  }
  return data;
}

export function useCatalog<T>(path: string) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<Error>();
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api<T>(path).then(
      (value) => {
        if (active) setData(value);
      },
      (reason) => {
        if (active) setError(reason);
      },
    );
    return () => {
      active = false;
    };
  }, [path, attempt]);
  return {
    data,
    error: error?.message ?? "",
    notFound: error instanceof ApiError && error.status === 404,
    retry: () => {
      setError(undefined);
      setAttempt((n) => n + 1);
    },
  };
}

export type Match = {
  id: string;
  name: string;
  matched_interests: string[];
  examples: string[];
  description: string;
  overlap: number;
  cosine: number | null;
};

export type HybridMatch = Match & {
  score: number;
  components: {
    semantic: number | null;
    interests: number;
    budget: number;
    activities: number;
    duration: number;
    completeness: number;
  };
  scheduled_activities: string[];
  activity_interests: string[];
  scheduled_days: number;
  budget_status: Exclude<Estimate["status"], "unavailable">;
  missing_categories: string[];
};

export type Rankings = {
  hybrid?: HybridMatch[];
  semantic: Match[] | null;
  baseline: Match[];
};

export type Amount = { low: number | null; high: number | null };
export type Estimate = Amount & {
  simulated?: boolean;
  catalog_subtotal?: Amount;
  unresolved?: string[];
} & (
    | { status: "unavailable"; reason: string; minimum_days?: number }
    | {
        status: "within" | "over" | "range" | "incomplete";
        remaining: number | null;
        shortfall: number;
        possible_overrun: number | null;
        per_person_low: number | null;
        per_person_high: number | null;
      }
  );

type Charge = Amount & {
  simulation?: Simulation;
  name: string;
  quantity: number | null;
  capacity: number | null;
  unit: string | null;
  rate_low: number | null;
  rate_high: number | null;
  evidence: string | null;
  checked_on: string | null;
  source_url: string | null;
  reason: string | null;
};

export type Stop = {
  source_url?: string;
  permit_url?: string;
  start: string;
  end: string | null;
  kind: "transport" | "stay" | "walk" | "activity" | "free" | "meal";
  leave_at?: string;
  walk_minutes?: number;
  visit_minutes?: number;
  back_at?: string;
  name: string;
  note: string;
};

export type StopEdit = {
  place_id: string;
  action: "fit" | "replace" | "extend";
  ticket_id: string | null;
};

export type TripChanges = {
  days?: number;
  stops?: StopEdit[];
  early_buses?: boolean;
  outbound?: "default" | "private_car";
  entry_id?: string | null;
};

type Day = Amount & {
  day: number;
  title: string;
  incomplete: boolean;
  simulated?: boolean;
  events: Stop[];
};
export type Choice = {
  edit: StopEdit;
  days: number;
  day: Day;
  start: string;
  end: string;
  replaces: string | null;
  summary: Estimate;
  missing: string[];
  delta: Amount;
};

export type Nearby = {
  id: string;
  name: string;
  access: string;
  reason?: string;
  tickets: { id: string; name: string; price: number | null }[];
  choices: Choice[];
  without?: { days: number; stops: StopEdit[]; summary: Estimate };
};

export type Alternative = {
  id: string;
  name: string;
  early_buses: boolean;
  summary: Estimate;
  shared: string[];
};

export type Plan = {
  summary: Estimate;
  days: Day[];
  nearby?: Nearby[];
  changes?: { place_id: string; day: number }[];
  budget_help: {
    cheaper: { summary: Estimate; saving: number; out: string; back: string } | null;
    alternatives: Alternative[];
  } | null;
  charges: (Amount & { name: string; simulated?: boolean; incomplete: boolean; lines: Charge[] })[];
  entry_options: { id: string; category: string }[];
  car: boolean;
  can_switch: boolean;
};

export function postAuth<T>(path: string, body: object = {}) {
  return api<T>("auth/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-TripSathi": "1" },
    body: JSON.stringify(body),
  });
}
