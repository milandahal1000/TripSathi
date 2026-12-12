# Saved trips and recommendation ratings

## Try it locally

1. Open recommendations and sign in. On the isolated Phase 4 preview, the frontend uses port 15184 and the API uses 18084. It has its own PostgreSQL volume and accounts.
2. Request two days in April, a maximum budget of NPR 50,000 and the interest trekking. Rate Rara Lake with zero stars, then change it to five. Look it up again to see the stored rating.
3. Select Rara Lake, use Rara Lake as your starting point, allow 90 minutes for the visit and enter NPR 2,500 per day. Generate, name and save the trip. Open **My trips** and select **View itinerary**. Both days are preserved, including the empty day. Estimated expenses total NPR 5,000.
4. Reload and sign in again. Open the saved itinerary, then use **Delete** on its card. **Keep trip** or Escape cancels the confirmation.

## Why the saved plan stays reproducible

The generation response includes a fingerprint of the server's calculated result. Saving sends the original planning inputs and the reviewed fingerprint. The server recalculates the plan and compares it with that fingerprint. A difference returns HTTP 409 and prompts a new preview. A fully infeasible itinerary cannot be saved. The server records each scheduled stop plus a snapshot of the result, including daily allowances, geographic coordinates, route geometry and omission reasons, in one transaction. The daily allowance covers all expenses, so individual stops have no separate charge.

Each save action has a UUID scoped to the owner. A repeated or simultaneous identical save returns the existing trip. Opening a saved trip reads the snapshot directly from PostgreSQL. This preserves its history across catalog edits, route outages and application restarts. Older records without a full snapshot show their available recorded details.

## Authenticated API

| Method and endpoint | Behaviour |
| --- | --- |
| `POST /api/v1/itineraries` | Accepts `title`, `start_name`, `save_key`, `preview_hash` and `trip` (the original generation request). Returns a saved summary. |
| `GET /api/v1/itineraries?offset=0&limit=12` | Lists the current account's trips, newest first, with a next-page flag. |
| `GET /api/v1/itineraries/{id}` | Returns the owner's saved plan. |
| `DELETE /api/v1/itineraries/{id}` | Deletes the owner's itinerary and its stop rows. Returns 204. Missing and other-account IDs return 404. |
| `POST /api/v1/ratings` | Accepts `{"destination_id":"D048","stars":0}`. Each user/destination pair has one current integer rating. Repeated submissions update it atomically. |
| `POST /api/v1/recommendations` | Includes `your_rating` on each result. An unrated result returns `null`. |

Run `docker compose up -d --build --wait` to apply migration `20261211_05` and start the stack. The HTTP/PostgreSQL regression runs in CI. To reproduce it against a disposable seeded instance, set `TRIPSATHI_TEST_API` to its API root (including `/api/v1`) and `DATABASE_URL` to that same PostgreSQL database, then run `uv run --frozen pytest -q tests/test_saved_journey.py` from `backend/`. The test removes its own temporary accounts. Aggregate evaluation uses the separate [approved survey protocol](phase4-evaluation-protocol.md).
