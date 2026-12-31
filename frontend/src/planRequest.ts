import type { Result } from "./api";

const key = "tripsathi:itinerary:v1";

// Only the inputs needed to reproduce an itinerary. Never include the matching
// note, account, saved snapshot or other server response fields.
export function planRequest(result: Result) {
  return {
    origin: result.origin,
    days: result.days,
    party_size: result.party_size,
    budget_npr: result.budget_npr,
    interests: result.interests,
    destination_id: result.destination_id,
    entry_id: result.entry_id,
    outbound: result.outbound,
    early_buses: result.early_buses,
    stops: result.stops,
  };
}

export function rememberPlan(result?: Result) {
  try {
    sessionStorage.removeItem(key);
    if (result) sessionStorage.setItem(key, JSON.stringify(planRequest(result)));
  } catch {
    // Private browsing or storage limits should never block planning.
  }
}

export function lastRequest() {
  try {
    const raw = sessionStorage.getItem(key);
    if (!raw) return;
    const request = JSON.parse(raw);
    if (request?.destination_id) return planRequest(request);
  } catch {
    rememberPlan();
  }
}
