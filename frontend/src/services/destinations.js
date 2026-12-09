/** Client helpers for the versioned destination catalog API. */

export const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1"
).replace(/\/$/, "");

async function readResponse(response) {
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const message =
      typeof payload?.detail === "string"
        ? payload.detail
        : "The destination service returned an error.";
    throw new Error(message);
  }
  return payload;
}

export async function listDestinations(
  { query, province, tag, budgetTier, page = 1, pageSize = 12 },
  signal,
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (query?.trim()) params.set("q", query.trim());
  if (province?.trim()) params.set("province", province.trim());
  if (tag?.trim()) params.set("tag", tag.trim());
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
