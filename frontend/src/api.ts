import { useEffect, useState } from "react";

export function label(tag: string) {
  return tag === "food" ? "Local food" : tag[0].toUpperCase() + tag.slice(1);
}

export type Destination = {
  id: string;
  name: string;
  district: string;
  tags: string[];
  description: string;
  source_url: string;
  access: string;
};

type Price = {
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
  origin: string;
  days: number;
  party_size: number;
  budget_npr: number;
  destination: string | null;
  destination_id: string | null;
  available_ids: string[];
  rankings?: Rankings;
  warning: string | null;
};

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch("/api/" + path, {
    signal: AbortSignal.timeout(10000),
    ...init,
  }).catch(() => null);
  const data = await response?.json().catch(() => null);
  if (!response?.ok || !data) {
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Couldn’t reach TripSathi. Check the connection and try again.",
    );
  }
  return data;
}

export function useCatalog<T>(path: string) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api<T>(path).then(
      (value) => {
        if (active) setData(value);
      },
      (reason) => {
        if (active) setError(reason.message);
      },
    );
    return () => {
      active = false;
    };
  }, [path, attempt]);
  return {
    data,
    error,
    retry: () => {
      setError("");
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

export type Rankings = {
  semantic: Match[] | null;
  baseline: Match[];
};
