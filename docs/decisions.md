# Implementation decisions

## AUTH-02 — Email, phone and Google sign-in (2026-12-09)

The student explicitly requested registration and login with email and/or
phone, plus Google sign-in. Local accounts keep password authentication; phone
numbers use E.164 format and may coexist with email on the same account. SMS
verification is deferred because no provider or verification workflow is
configured. The UI and API must not describe a phone number as verified.

Google Identity Services sends an ID token to the backend. The existing PyJWT
crypto dependency verifies its RS256 signature against Google's rotating JWKS
and checks OIDC claims against `GOOGLE_CLIENT_ID`. Google `sub` is the unique
federated ID. Verified Gmail and Workspace emails may link to a matching local
account; other collisions are rejected rather than auto-linked. First-time
Google sign-in creates a passwordless account.

The forward migration keeps existing email/password accounts intact. Downgrade
is rejected if phone or Google accounts exist, because reverting then would
discard a sign-in method or account.

## AUTH-03 — New password requirements (2026-12-10)

Milan requested a minimum of eight characters, including at least one uppercase letter, one number and one special character. Both registration paths use the same rules, with the existing 128-character upper limit. The form and API count Unicode characters and accept punctuation or a symbol for the special character. Sign-in verifies the account's stored password hash so travelers who registered under the earlier policy can still sign in.

## REC-01 — Phase 2 recommendation rules (2026-12-10)

Milan confirmed the following choices on 10 December.

- The budget range covers the whole trip in NPR. Compare the upper bound with estimated daily cost × trip days. The lower bound is informational.
- March–May is dry, June–September monsoon, October–November post-monsoon and December–February winter. Eligibility requires a suitable month record with a source. A season label alone cannot establish suitability.
- Count repeated normalized interests in the traveler vector. Count each distinct matching tag once in the comparison baseline. Both rankers use the same eligible destinations and stable destination ID to resolve ties.

The proposal permits one 20% budget increase if fewer than three records pass the original filters. The response must identify the effective cap and any increase above the original budget for each result.

## REC-02 — Cost and seasonal evidence in the supplied planning CSV (2026-12-10)

The original 19 fields match the catalog for every ID. The new file supplies a daily NPR range. We use its upper endpoint as the estimate in REC-01 so a traveler can see whether the more expensive end of the estimate fits. The explanation retains the row ID and both endpoints. The daily prices come from broad travel-guide estimates. Fee references in separate columns do not establish the cost of a day, and the recommender does not add a separate permit charge.

A destination qualifies for a month when the CSV labels that month `Peak` and the published destination-specific season includes it. The pilot corroborates 12 destinations using Nepal Tourism Board sources. Other destination-months retain their original labels in the evidence notes with suitability `unknown`. The importer fills missing costs and month rows once per destination. Existing values and subsequent administrator edits take precedence. [Data review and source register](phase2-data.md)

## REC-03 — Optional travel month for recommendations (2026-12-10)

Milan requested flexible dates for destination recommendations. Leaving the month blank skips the seasonal check. The engine considers active destinations with a daily cost estimate, applies the trip budget and single 20% relaxation, then ranks by the existing interest score. A flexible-dates result makes no claim about year-round suitability. Supplying a month from 1 through 12 activates the sourced suitability requirement in REC-02, including after budget relaxation.

## PLAN-01 — Daily schedule, driving and expense rules (2026-12-10)

Milan approved an eight-hour default for combined driving and visits, adjustable by the traveler. Day one starts at the chosen base. Each subsequent day starts at the preceding day's last stop, including across empty days. Driving times come from OpenRouteService. A missing leg cannot be used. Co-located stops need no driving.

The traveler enters an all-inclusive estimated daily allowance covering food, lodging, transport and entry fees. Charge it once for every requested day, including days with no visits. Compare the sum to the original total budget. A recommendation's relaxed cap and daily price range do not enter the planner's expense calculation. When a catalog visit duration is missing, the traveler may specify planned time on site. Record the origin of each duration in the output.

## TRIP-04 — Saving itineraries and rating recommendations (2026-12-11)

Phase 4 branches from the reviewed Phase 3 commit while Milan handles the Phase 3 merge. An authenticated traveler may keep one editable rating from zero through five whole stars for each destination. Absence of a row means unrated. Ratings are private to the account and do not alter the TF-IDF ranking.

The approved survey targets 20 consenting travelers and uses separate anonymous profile-specific judgments. [Evaluation protocol](phase4-evaluation-protocol.md)

## ACCOUNT-01 — Profile settings and dashboard (2026-12-12)

Travelers can opt into saved recommendation defaults. A nullable JSONB field on their account holds one validated TravelerProfile. This reuses the trip budget, optional month and repeated interest rules. Editing the defaults leaves saved itineraries and ranking unchanged. Changing login details requires the current password. Linked Google email is read-only. Changing a password revokes every session.

The admin overview counts registered accounts, catalog records, saved itineraries and current in-app ratings. Zero stars counts as a rating. Province coverage counts active records. Destination popularity counts distinct saved itineraries containing each place, including historical stops. Administrators receive aggregates without traveler identifiers. Anonymous survey judgments and evaluation metrics remain separate.

## MAP-01 — Local driving directions (2026-12-12)

Use the same OpenRouteService driving profile for the planning matrix and road lines. An optional private Compose service lets the project run with a Nepal extract when no hosted key is available. In testing, the default directions radius of 400 m excluded a road the matrix found about 851 m from the Shivapuri point. Both now allow 2 km locally. The local directions distance limit covers multi-stop days while the planner still enforces the traveler's daily time limit. A route ends on the road network. Walks between roads and landmarks remain outside the driving estimate.

A failed waypoint request leaves a gap for that day. Stop making additional directions calls after a provider outage or rate limit. Preserve the original itinerary and driving totals in both cases.

## EXPLORE-01 — Direct itinerary planning (2026-12-12)

Explore and Recommendations share the itinerary form, server-side eligibility checks, ranking, greedy planner and save operation. The public catalog returns the months with suitable evidence for places that also have coordinates and cost estimates. A place with coordinates can be a departure point even if no visit month has been established. Starting there does not add a visit.

Selections stay in memory across catalog searches, pagination, details and sign-in. Signing out or leaving the catalog clears the draft. Saving a plan remains an explicit action. No survey data or seasonal criteria changed.
