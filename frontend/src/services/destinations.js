/** Client helpers for the versioned destination catalog API. */

export const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1"
).replace(/\/$/, "");

async function readResponse(response) {
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map(({ loc, msg }) => `${loc.slice(1).join(".")}: ${msg}`).join(" ")
      : (typeof detail === "string" ? detail : "The destination service returned an error.");
    throw new Error(message);
  }
  return payload;
}

export async function listDestinations(
  { query, province, tag, budgetTier, planningOnly, page = 1, pageSize = 12 },
  signal,
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (query?.trim()) params.set("q", query.trim());
  if (province?.trim()) params.set("province", province.trim());
  if (tag?.trim()) params.set("tag", tag.trim());
  if (planningOnly) params.set("planning_only", "true");
  if (budgetTier) params.set("budget_tier", budgetTier);

  const response = await fetch(`${apiBaseUrl}/destinations?${params}`, { signal });
  return readResponse(response);
}

export async function getDestination(destinationId, signal) {
  const response = await fetch(
    `${apiBaseUrl}/destinations/${encodeURIComponent(destinationId)}`,
    { signal },
  );
  return readResponse(response);
}

export async function accountRequest(token, path, { method = "GET", body, signal } = {}) {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body && { "Content-Type": "application/json" }),
    },
    ...(body && { body: JSON.stringify(body) }),
    signal,
  });
  if (response.status === 204) return null;
  return readResponse(response);
}

export function adminDestinations(token, path, options) {
  return accountRequest(token, `/admin/destinations${path}`, options);
}

export async function getRecommendations(token, profile, signal) {
  const response = await fetch(`${apiBaseUrl}/recommendations`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify(profile),
    signal,
  });
  return readResponse(response);
}

export async function findStartingPlaces(token, name, signal) {
  const query = new URLSearchParams({ q: name });
  const response = await fetch(`${apiBaseUrl}/itineraries/starting-places?${query}`, {
    headers: { Authorization: `Bearer ${token}` }, signal,
  });
  return readResponse(response);
}

export async function generateItinerary(token, itinerary, signal) {
  const response = await fetch(`${apiBaseUrl}/itineraries/generate`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify(itinerary), signal,
  });
  return readResponse(response);
}
