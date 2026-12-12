# TripSathi implementation checklist

This checklist tracks implementation against the repository `agents.md` and the full proposal in `docs/project_proposal_Milan.pdf`. A box is checked only when the work exists and the stated evidence has been recorded. Untested work stays incomplete.

## Current state (11 December 2026)

- [x] Read the repository's `agents.md` (lowercase filename in this checkout).
- [x] Read all 24 pages of the proposal, including the architecture, use-case, ERD and Gantt figures.
- [x] Create feature branch `feature/phase1-scaffold` before implementation.
- [x] Confirm Docker Engine 29.10.1 and Docker Compose 5.8.1 are installed. The student supplied successful `sudo docker info` output; the December 10 verification also used Docker directly from the project shell.
- [x] Scaffold pinned React/Vite/Tailwind and FastAPI/SQLAlchemy/Alembic dependency environments; lockfiles are present.
- [x] Add an honest responsive landing shell and versioned database health endpoint with tests.
- [x] Confirm `data/destinations.csv` exists with 162 records and the expected 19 columns.
- [x] Obtain a verified temporary Node.js 24.23.0 LTS runtime in `/tmp` for frontend checks. It is not a system installation.
- [x] Reconcile destination/user/itinerary metadata against the proposal ERD and the suggested extensions in `agents.md`.
- [x] Start M1 backend catalog work on dedicated branch `feature/destination-catalog`.
- [x] Add public destination list/detail API, a validated CSV import command and frontend catalog views; automated checks pass.
- [x] Start separate account UI branch `feature/auth-frontend`; register/login/sign-out views call the proposed auth API contract and keep tokens in memory only.
- [x] Start backend implementation on `feature/backend-core`; auth, admin CRUD, automatic container migrations and catalog import are implemented and pass automated checks.
- [x] Start phone and Google auth backend work on `feature/phone-google-auth` without staging the student's unrelated workspace files.
- [x] Raise the backend dependency download timeout after the Docker build hit uv's 30-second SciPy download timeout; keep uv installation in its own cacheable image layer.
- [x] Confirm the rating scale before adding the sixth (`ratings`) table.
- [x] Import daily NPR cost ranges for 162 destinations and source seasonal eligibility for a 12-destination pilot. [Phase 2 data review](phase2-data.md)
- [ ] Curate visit-minute estimates and direct source metadata for itinerary planning.
- [x] Build and start the full Docker Compose stack; backend startup applied migrations and imported all 162 destination records.
- [x] Live HTTP smoke-check health, catalog list/detail, registration, login, current-user, logout and token revocation against PostgreSQL; delete the temporary verification account afterward.
- [x] Live-check administrator destination list/create/update/soft-delete against PostgreSQL and remove temporary test data.
- [x] Finish the administrator catalog screens, extend phone/Google sign-in UI, and cover their primary flows with frontend tests.
- [x] Rebuild and restart the Compose application; verify API health, all 162 imported destinations, frontend HTTP 200, and database-volume persistence after a PostgreSQL restart.
- [ ] Configure a real Google web OAuth client and complete a real Google sign-in.
- [x] Review the Phase 2 traveler journey at desktop and mobile widths, including keyboard focus and result expansion. The Phase 1 admin screens still have a separate outstanding visual check.

## Milestones

### M0 — Repository and runnable foundation

- [x] Add pinned backend and frontend dependencies and document tool versions.
- [x] Scaffold React + Tailwind frontend with development, lint, test and build commands.
- [x] Scaffold FastAPI modular monolith and versioned `/api/v1` routes.
- [x] Add PostgreSQL service, persistent volume and health check; Compose syntax is validated.
- [x] Add environment-based configuration and `.env.example`; keep real secrets out of Git.
- [x] Add backend and frontend container definitions and Docker Compose wiring; Compose syntax is validated.
- [x] Add the initial migration for users, destinations, destination months, itineraries and itinerary items; include the confirmed metadata fields.
- [x] Add a forward migration for `users.token_version`, used to revoke tokens at logout.
- [x] Add the ratings table after the scale is approved. Migration `20261211_05` enforces 0–5 stars and a unique traveler/destination pair.
- [x] Configure the backend container to apply migrations and import the bundled CSV before starting the API; startup is idempotent for the checked-in dataset.
- [x] Verify image builds, clean container startup, database health/readiness, automatic schema migration and catalog import; services are running.
- [ ] Verify clean shutdown behavior without removing the PostgreSQL data volume.

### M1 — Accounts and destination browsing (Phase 1)

- [x] FR1 backend: registration, login, current-user and logout routes; Argon2id, 30-minute JWTs, token-version revocation, strict validation, no public role assignment and auth rate limiting.
- [x] FR1 extension: registration accepts email and/or E.164 phone; login accepts either identifier; Google ID-token sign-in creates or resolves traveler accounts.
- [x] FR1. Apply the revised password policy on account creation and accept existing credentials at sign-in. Auth validation errors exclude submitted values. Verified length boundaries, uppercase letters, digits, symbols, and the existing-account sign-in path with 90 backend tests and 16 frontend tests passing on the feature branch. Ruff, ESLint and the production build passed. [Password requirements](authentication.md)
- [x] Apply migration `20261209_03` to live PostgreSQL and verify registration/login by email and phone, `/me`, logout revocation and temporary-account cleanup.
- [ ] Verify Google sign-in against a real Google web client; `GOOGLE_CLIENT_ID` is not configured yet.
- [x] FR1 live integration: register/login/current-user/logout and verify a revoked token is rejected against PostgreSQL.
- [x] FR10 backend: admin-only destination list/create/read/update/soft-delete routes; promote the first admin only from the trusted container CLI.
- [x] Backend destination browsing: paginated searchable list, province/tag/budget-tier filters and active-record detail; responses include provenance and uncertainty metadata.
- [x] Frontend destination browsing: list/detail views, filters, pagination, loading/empty/error states and honest data-status display.
- [x] Frontend registration/login/sign-out dialog with server errors, loading state, keyboard dismissal and in-memory token handling.
- [x] Restyle the landing page, destination catalog, detail view and auth dialog from the TripSathi Stitch design using its supplied palette, typography, photography, spacing and responsive card/filter layout.
- [x] Admin destination management screens for listing, creating, editing and soft-deactivating records; route is only rendered for an administrator session.
- [x] Add a CSV import command with header/value validation, duplicate-ID rejection, provenance retention and insert-only upsert by default.
- [ ] Extend source URLs and license coverage beyond the Phase 2 seasonal pilot. Visit-minute estimates are still outstanding.
- [x] Add backend tests for search/filter query construction, pagination response metadata, CSV validation and import conflict behavior.
- [x] Add unit tests for auth validation, hashing, token verification/revocation, role checks, rate limits, admin input constraints and database error responses.
- [x] Verify auth, public catalog list/detail and catalog import with live PostgreSQL and HTTP requests.
- [x] Verify admin destination list/create/update/soft-delete with live PostgreSQL and HTTP requests.
- [x] Verify admin catalog API access is rejected without authentication; frontend tests cover phone-only registration/login, Google credential handoff, admin create flow and account-dialog keyboard dismissal.
- [x] Rebuild the Compose stack; health and catalog API returned successfully with 162 destinations after PostgreSQL restart, confirming the mounted database volume preserved imported records.
- [ ] Visually review desktop/mobile layouts in a browser against the live catalog; Phase 2 review covered the recommendation journey.

### M2 — Recommendations and explanations

- [x] FR2–FR5. Make travel month optional for recommendations. With flexible dates, the app checks the trip budget and ranks by interests. Selecting a month also checks sourced suitability. [Decision REC-03](decisions.md)
- [x] Record the student's approved budget, season, traveler vector and baseline decisions in [REC-01](decisions.md).
- [x] FR2. Validate the total budget range in NPR, trip days, optional travel month and normalized interests in the authenticated recommendations API.
- [x] FR4. Apply all twelve approved month mappings. Every candidate requires a numeric daily cost. Selecting a month also requires a sourced suitability record for that month.
- [x] FR3. Fit destination TF-IDF weights on all active records using raw counts and unsmoothed base-10 IDF. Compute cosine only for eligible destinations and resolve ties by destination ID.
- [x] Build a versioned index offline, load it at startup and fingerprint the active destination IDs and tags. Tag counts are independent of row order.
- [x] Refresh after admin catalog edits in a background worker. Publish atomically and report stale/unavailable indexes with HTTP 503.
- [x] Apply the single 20% budget relaxation when fewer than three destinations fit, retaining the month and evidence requirements.
- [x] FR5. Return estimated trip cost, original/effective budget caps, per-result excess, month evidence and actual cosine contributions.
- [x] FR5. Show the trip estimate, daily range and fee assumptions in the traveler card. Keep import filenames and row IDs in the source record. Verified the one-day Ilam example in the frontend test and a seeded result in Chromium against the running Docker stack. All 17 frontend tests, ESLint and the production build passed on the feature branch.
- [x] Connect the traveler preference form to the API and render ranked results, score contributions, seasonal sources, budget relaxation and no-result states. Verify desktop, mobile and keyboard interaction.
- [x] Exercise both proposal examples, ties, empty and unknown interests, zero vectors, eligibility boundaries, and a baseline comparison on the same synthetic candidates.
- [x] Curate traceable daily cost estimates with an explicit range and source seasonal suitability for a real pilot set. The planning seed adds costs for all 162 records and 62 suitable months across 12 destinations. Seven qualify in April before budget filtering.
- [x] Compare TF-IDF and distinct-tag overlap on the same seven April candidates in a regression test using the supplied catalog.

**Backend verification before the planning CSV was added, 10 December.** An isolated Compose project built the backend, migrated a fresh PostgreSQL database and imported the seed. A signed-in traveler received HTTP 200 with an empty list for April. Missing credentials returned 401 and month 13 returned 422. Four synthetic records exercised a two-day budget of NPR 100. A destination at NPR 120 survived the single relaxation with an excess of NPR 20. A destination at NPR 120.02 and one marked unsuitable were excluded. Editing tags changed the order and deactivation removed a result. A backend restart preserved the index fingerprint, ranking and explanations. The live check used a disposable database.

**Phase 2 acceptance, 10 December.** In Chromium at 1440 × 1000 and 390 × 844, a signed-in traveler saw seven April matches for trekking, three days and a total cap of NPR 50,000. Rara Lake ranked first (cosine 0.77536, estimate NPR 46,500). With the cap reduced to NPR 27,000, Shivapuri Nagarjun qualified at NPR 30,300 under a relaxed cap of NPR 32,400. July returned an explanation for zero matches. Keyboard focus reached the form and Enter expanded the evidence. Both viewports had zero console errors and no horizontal overflow. On the disposable database, an admin tag change refreshed the index and clearing the cost removed Rara from the results.

| Browser evidence | Preferences | Expanded result |
| --- | --- | --- |
| Desktop | [Form](evidence/phase2/desktop-preferences.jpg) | [Cost, season and score](evidence/phase2/desktop-results.jpg) |
| Mobile | [Form](evidence/phase2/mobile-preferences.jpg) | [Cost, season and score](evidence/phase2/mobile-results.jpg) |

### M3 — Itinerary planning, maps and expenses

- [x] Start `phase/03-itinerary-planning` from the merged Phase 2 tip on `main`. Record the approved daily limit, overnight location, routing and expense decisions in [PLAN-01](decisions.md).
- [x] Audit current planner inputs. All 162 active records have coordinates. Zero have stored visit-minute estimates. Neither CSV nor the supplementary interest-tag workbook provides those minutes. Keep missing durations explicit.

- [x] FR6. Enter a named starting point and resolve it to a settlement or active catalog destination. Verified Kathmandu, ambiguous and missing names, and Rara Lake on desktop and mobile. [Place-name search and sources](phase3-itinerary.md#finding-a-starting-point-by-name)
- [x] FR6. Select ranked stops in the browser and submit them with the authenticated traveler’s profile. The API recalculates eligibility and fit and rejects duplicate selections. A new search clears the selection.
- [x] FR7: Implement deterministic greedy insertion under per-day time, season and overall budget constraints; recalculate travel, visit and cost totals on the server.
- [x] Return partial/infeasible status, unassigned IDs with reasons, day totals and assumptions; never silently drop or duplicate destinations.
- [x] Implement the OpenRouteService matrix and GeoJSON adapter, a server-only API key, bounded cache, socket timeout and explicit unavailable legs. Verified normal, asymmetric, missing, malformed, timeout and rate-limited responses with mocked provider tests. A real credential is still needed for hosted-route verification.
- [x] Display the starting location, scheduled stops, road times and distances on an attributed OpenStreetMap. Draw supplied directions geometry when available. Browser checks covered a provider fixture with a route line and a live outage with markers only.
- [ ] Verify a successful drive between distinct locations against hosted OpenRouteService with a configured server-side key.
- [x] Return and display the daily allowance, expense assumption and total for all trip days. A two-day trip at NPR 2,500 per day totals NPR 5,000 even with an empty day. NPR 25,000.01 per day exceeded the NPR 50,000 original cap.
- [x] Compare greedy insertion with exhaustive ordered subsets and day partitions. On three synthetic fixtures the fit-score gaps were 0.30, 0 and 0. Every scheduled route satisfied the limits. Reproduce with `uv run --frozen pytest -q -s tests/test_itinerary_planner.py` in `backend/`. The full backend suite passed 103 tests at this milestone.

**Phase 3 acceptance, 10 December.** On a fresh Docker/PostgreSQL catalog the API returned a complete Rara Lake visit, a partial itinerary during a routing outage, and an infeasible over-budget itinerary. Chromium checks covered keyboard selection, focus, results, attribution and resetting a selection on desktop (1440 × 1000) and mobile (390 × 844). An isolated provider fixture exercised a two-day trip with a driving leg and a rendered route line. The hosted driving check awaits a key. [Walkthrough, timings and browser captures](phase3-itinerary.md)

### M4 — Saved trips, ratings and evaluation

- [x] Start `phase/04-saved-trips-and-ratings` at Phase 3 commit `5a71b45` with the student's approval to keep PR #8 open.
- [x] Record whole-star ratings from 0 to 5, one editable value per traveler and destination. Zero is a recorded judgment. Missing means unrated.
- [x] Record the [approved anonymous survey protocol](phase4-evaluation-protocol.md) before collection.

- [x] FR8. Save, list, inspect and delete the signed-in traveler’s own itineraries. The Docker/PostgreSQL regression verifies two concurrent saves produce one trip, a second user receives 404, partial plans keep omissions, and deleting a trip removes its ordered stops.
- [x] FR9. Persist 0–5 whole stars per traveler and destination. The authenticated regression writes zero, updates it to five, checks a second account independently and rejects six.
- [x] Verify the Stitch My Trips layout at 1440 × 1000 and 390 × 844. Generate and save a trip, reopen it after a full reload and fresh sign-in, cancel a keyboard-triggered deletion and then delete. A desktop run also restarted PostgreSQL before reopening.
- [x] Exercise the included HTTP regression against the isolated seeded Docker stack. After integrating the changes already on main, the full suite passed 130 backend tests and 23 frontend tests. Ruff, ESLint and the production build passed.

### Phase 5 — Evaluation and hardening

Started on 11 December 2026 from current main with the reviewed Phase 4 changes. Froze the public 162-destination catalog, implemented blinded survey packets and tested scoring against the approved protocol. Survey collection is underway. No real comparison scores are available. [Collection and reproduction guide](phase5-evaluation.md)

- [x] FR6–FR7 — Enable Docker routing with a local Nepal road network. Verified both matrix and directions endpoints on Kathmandu → Patan Durbar Square → Bhaktapur Durbar Square, with 287 road coordinates. An unreachable location returned null travel times. All 151 backend tests passed against the separate seeded test stack.
- [x] FR6–FR8 — Show full-trip and daily driving lines, pin order, driving estimates and route gaps. Verified [the local routing walkthrough](phase3-itinerary.md#local-routing-without-an-api-key) on the unmodified catalog in Chromium. Keyboard Enter generated a trip and the route selector switched days. The desktop (1366 × 900) and mobile (390 × 970) layouts fit without horizontal scrolling. Saved trips reopened with both road lines. No live hosted key was used.
- [x] FR6 — Expose supported months on Explore cards and details, with a paginated itinerary filter. Checked list, count, detail and missing evidence against an isolated seeded PostgreSQL API. All 153 backend tests passed using `uv run --frozen pytest -q`. Seasonal evidence and the evaluation catalog are unchanged.
- [x] FR6–FR8 — [Plan from Explore](../README.md#plan-a-trip-from-explore). Space selected Chitwan on a card, the Shivapuri detail page added a second stop and sign-in preserved the Kathmandu Durbar Square origin. Enter generated a complete two-day November trip. Both road lines reopened in My trips. Chromium desktop (1366 × 930) and mobile (390 × 844) fit without horizontal overflow or console errors. Only places with supported months are available as visits.
- [ ] FR11 (Could): Add an admin evaluation view only after core Must requirements are complete.
- [x] Implement precision@k and NDCG@k with hand-checked fixtures, judgment coverage and a documented short-list policy.
- [x] Prepare the Google Forms intake and personalized 0–5 rating questions. On 12 December 2026, updated the published intake’s second section with the study purpose, study code guidance and examples for the month, days, whole-trip NPR budget and interests. Verified the text through the signed-out responder link. [Researcher instructions](phase5-evaluation.md#conduct-the-survey-with-google-forms)
- [x] Freeze a survey protocol with consent, anonymization, sample size, rating threshold and k before collecting actual ratings.
- [x] Implement versioned per-profile and macro JSON/CSV exports and verify them with a synthetic survey round trip. Actual survey results await collection.
- [ ] Compare TF-IDF and the baseline using consented survey judgments in the evaluation phase.
- [x] Measure recommendation HTTP latency against the isolated 162-destination Docker stack. Across two 100-request warm batches, p95 was 34.4 ms at concurrency 1 and 117.1 ms at concurrency 4. The first recommendation took 52.6 ms. [Conditions and raw samples](phase5-evaluation.md#recommendation-api-latency)
- [x] Verify identical offline and live ranking responses for all twelve months and run 143 backend tests including the PostgreSQL traveler journey.

### M5 — Release, report and viva evidence

- [ ] Complete backend unit/integration tests, frontend tests, end-to-end tests and CI lint/test/build gates.
- [ ] Verify access control, cross-user ownership, admin escalation, invalid input, database/index/provider failure and secrets handling.
- [ ] Verify responsive/keyboard usability; document deployment, migrations, seeding, index build, evaluation and database backup/restore.
- [ ] Produce SRS, architecture/use-case/ERD diagrams, API docs, traceability matrix, test report, recommendation evaluation report, APA final report and demo walkthrough.
- [ ] Deploy only to an approved target; rehearse the demo and record real evidence and remaining limitations.

## Requirement traceability

| Requirement | Acceptance evidence | Status |
|---|---|---|
| Destination browsing | paginated search/list/detail/filter tests; frontend loading/error states; live catalog returned 162 records after database restart | Implemented and live verified; visual browser review pending |
| FR1 — secure register/login/logout | API and UI tests; password hash and logout/revocation behavior; email/phone login and Google credential flow | Implemented; email/phone verified against live PostgreSQL, Google awaits configured client ID |
| FR2 — budget, days, optional month, interests | Validated request and live 422 for invalid month | Verified end to end on desktop and mobile |
| FR3 — filtered TF-IDF cosine ranking | Worked weight and cosine tests, live ranking after catalog edits | Verified on the planning seed and synthetic fixtures |
| FR4 — season mapping and exclusion | Twelve month labels, sourced suitable months and a live exclusion after relaxation | Verified against 12 sourced destinations and live seasonal exclusion |
| FR5 — explanations | API returns budget fit, month source and score contributions | Verified on expanded results in Chromium |
| FR6 — select destinations and request itinerary | Authenticated PostgreSQL and browser checks from ranked selection to generated trip, plus 401 and 422 tests | Verified on desktop and mobile |
| FR7 — daily assignment, cost and time constraints | Day handoff, time and budget boundaries, outage and omission reasons, and three exhaustive reference cases | Verified locally. Hosted road-time and geometry check awaits a key |
| FR8 — save/view/delete itineraries (Should) | PostgreSQL ownership and concurrent retry tests, browser save/reopen/delete | Verified on desktop and mobile, including a database restart |
| FR9 — persist recommendation ratings (Should) | Strict 0–5 validation, account isolation, edit and reload | Verified against PostgreSQL and in Chromium |
| FR10 — admin destination CRUD | Role-protected CRUD tests; live PostgreSQL CRUD; admin frontend create-flow and role-gated route tests | Implemented and API verified; rendered admin screen needs browser review |
| FR11 — admin evaluation view (Could) | Real evaluation results only; defer until Must items are complete | Deferred |
| NFR1 — under 3 seconds | Authenticated local HTTP benchmark, 162 active destinations | All 201 requests met the target under the documented one- and four-client workloads. [Evidence](phase5-evaluation.md#recommendation-api-latency) |
| NFR2 — security | Auth/input/role/ownership/security tests; production HTTPS and secrets configuration | Not started |
| NFR3 — usability | Automated keyboard/dialog coverage; desktop/mobile browser review | Recommendations, generated itineraries, saved trips and ratings verified in Chromium at two sizes. Wider app review pending |
| NFR4 — reliability | Controlled validation, DB, index and provider failure tests | Routing timeout, rate limit, invalid data and partial plans tested. Wider reliability review pending |
| NFR5 — maintainability | Modular code, tests, conventional commits and CI evidence | Not started |
| NFR6 — portability | Container startup, migrations, persistent volume and deployment guide | Not started |

## Decisions and blockers before dependent features

1. **Schema/data reconciliation:** the proposal ERD's names are retained (`users`, `destinations`, `destination_months`, `itineraries`, `itinerary_items`); the user approved including the suggested metadata (coordinates, tags, source metadata, nullable estimated costs/durations, and historical itinerary-item snapshots). The ratings table uses the approved 0–5 scale. The planning CSV adds daily cost ranges for all 162 records. The seasonal pilot has 12 destination-specific sources. Visit minutes and comprehensive source/license coverage are outstanding.
2. **Budget meaning.** The upper end of the total trip budget in NPR is the cap. The lower end is informational.
3. **Season evidence.** REC-01 records the approved month labels. REC-02 documents which months qualify using the supplied CSV and destination-specific sources.
4. **Baseline.** The approved baseline orders eligible destinations by distinct matching-tag count and then by destination ID.
5. **Traveler profile vector.** Repeated normalized interests count each time.
6. **Itinerary constraints.** The traveler approved an adjustable eight-hour day, a chosen initial base, overnight carry-over, OpenRouteService driving times and an all-inclusive allowance for every trip day. Missing road legs leave the affected stop unscheduled. [PLAN-01](decisions.md#plan-01--daily-schedule-driving-and-expense-rules-2026-12-10)
7. **Ratings and survey.** The approved protocol specifies 20 consenting travelers, a 3-star relevance threshold, cutoffs 3/5/10 and fully judged profiles. [Protocol and coverage rules](phase4-evaluation-protocol.md)
8. **Proposal wording conflict:** the algorithm explicitly says no model is trained and specifies offline TF-IDF indexing; the Gantt text says “model training” starts in week 4. Follow the explicit content-based algorithm unless the supervisor approves a change; describe this as index construction, not supervised training.
9. **Local tooling.** Docker Compose can access the daemon from the project shell. Phase 2 used Node.js 24 from the project’s Docker image and a temporary Chromium installation for browser checks.
10. **Auth contract:** access tokens last 30 minutes by default. Logout increments `users.token_version`, invalidating all active tokens for that user. The first admin is promoted by a trusted container CLI; registration never accepts a role. The in-memory rate limit is per backend process and must become shared before multi-worker deployment.

## Implementation notes for the viva

- **Three-tier modular monolith:** the browser calls the versioned FastAPI REST API, and only the API connects to PostgreSQL. Keeping the four project modules in one backend makes deployment simple while preserving service boundaries for explanation and testing.
- **Health check:** `GET /api/v1/health` runs `SELECT 1` and returns 503 with a generic response if PostgreSQL is unavailable. This tests the dependency the host actually needs and keeps database error details in server logs only.
- **Database sessions:** SQLAlchemy sessions are request-scoped and always closed. The engine uses `pool_pre_ping` to detect stale connections before using them.
- **Schema reconciliation:** use the proposal's six conceptual entities and table names; add the user's approved metadata extensions. Destination IDs remain strings such as `D001`, matching the CSV. Phase 4 adds the sixth table for the confirmed star scale.
- **Unknown values:** cost, visit duration and season evidence are nullable or explicitly `unknown`. This prevents missing data from being treated as free, zero-duration or in-season.
- **Provenance and historical plans:** destination and month rows can record source references, URLs, retrieval dates and license/evidence notes. Itinerary items keep visit, travel and cost snapshots so later catalog edits do not rewrite an already saved plan.
- **Data types and deletion:** NPR amounts use `NUMERIC(12,2)` rather than binary floating point. Destinations have an `is_active` soft-delete flag; itinerary references restrict hard deletion.
- **No fake destination content:** the landing page uses a CSS illustration and fetches real catalog data from the API. It reports unavailable catalog/API states explicitly and shows cost/duration as unavailable when unknown.
- **Ranking:** the offline index computes raw tag count × log10(N/df) across the active catalog. The API filters eligible destinations by cost and month before scoring. For a trekking-only profile, the overlap baseline ties every April candidate at one tag; cosine ranks Rara Lake first because trekking accounts for a greater proportion of its weighted vector.
- **Destination catalog import and browse API:** `GET /api/v1/destinations` supports stable pagination, text search and province/tag/budget-tier filters; `GET /api/v1/destinations/{id}` hides inactive records. The PostgreSQL CSV importer validates the 19-column source file, preserves IDs/tags/source notes/status, skips existing IDs by default, and updates only supplied source fields when explicitly requested. Best-month claims are labeled unverified; missing costs, visit durations, source URLs and licenses remain unknown.
- **Account API contract:** `POST /auth/register` accepts display name, password and email and/or E.164 `phone_number`; `POST /auth/login` accepts an `identifier` (email or phone) and password, while retaining the legacy `email` field. `POST /auth/google` accepts a Google Identity Services `credential`. The frontend exposes email/phone registration and login and conditionally displays the Google Identity Services button when `VITE_GOOGLE_CLIENT_ID` is configured.
- **Authentication:** passwords are Argon2id-hashed; local login errors do not distinguish unknown email/phone from a wrong password. HS256 access tokens require a unique 32-byte `JWT_SECRET` and expire after 30 minutes by default. The database token version is checked for every authenticated request; logout increments it, revoking tokens immediately across all devices. Auth attempts are limited to 10 per client IP per minute in this single-process MVP. Phone ownership is not SMS-verified because no provider is configured.
- **Google authentication:** the server validates the RS256 signature, issuer, audience and expiry with Google's rotating JWKS; Google `sub` is the unique federated identifier. `GOOGLE_CLIENT_ID` configures the accepted web client. First sign-in creates a passwordless account; only Gmail or Workspace identities can automatically link to an existing email account.
- **Admin bootstrap:** public registration always creates a traveler. Promote an existing account by email or E.164 phone using `python -m app.services.auth.promote_admin ACCOUNT_IDENTIFIER` from the trusted backend container; admin destination deletion is a soft delete to preserve itinerary references.

## Work log

| Date | Milestone | Evidence / command | Result |
|---|---|---|---|
| 2026-12-09 | Read instructions and proposal | `rtk cat agents.md`; `rtk pdfinfo`; `rtk pdftotext -layout`; inspected proposal pages 19–23 figures | 24 pages / 3,766 extracted words read; proposal diagrams reviewed |
| 2026-12-09 | Repository and environment inspection | `rtk git status`; file listing; Python/uv/Node/Docker version checks | Checkout had no frontend, backend or data directory; Python 3.14 and uv available; Node/npm unavailable; Docker/Compose installed |
| 2026-12-09 | Feature branch | `rtk git switch -c feature/phase1-scaffold` | Branch created; existing README/.gitignore changes preserved |
| 2026-12-09 | Backend/frontend scaffold | `uv sync --all-groups`; `npm install --package-lock-only`; `npm ci --ignore-scripts` | Backend and frontend dependency lockfiles generated; npm audit reported 0 vulnerabilities |
| 2026-12-09 | Backend health endpoint | `uv run pytest`; `uv run ruff check .`; `uv run ruff format --check .` (from `backend/`) | 3 unit tests passed; lint and formatting passed. Tests mock the DB and do not verify a live PostgreSQL connection. |
| 2026-12-09 | Frontend shell | `npm run test`; `npm run lint`; `npm run build` (from `frontend/`) | 2 tests passed; lint passed; Vite production build passed. |
| 2026-12-09 | Compose manifest | `docker compose config --quiet` with local placeholder variables | Configuration syntax passed; services were not started because this agent cannot access the Docker socket. |
| 2026-12-09 | Test issue and retest | `uv run pytest` and `npm run test` during iteration | FastAPI test-client calls hung in this environment, so backend verification uses direct route-function tests plus OpenAPI registration. The first frontend assertion exposed split heading whitespace and duplicate logos; both were corrected and the final suite passed. Live HTTP integration remains pending. |
| 2026-12-09 | Runtime hardening | Reviewed backend and frontend Dockerfiles | API container runs as a dedicated non-root user; frontend container uses the Node image's non-root `node` user. Image builds remain unverified until Compose can run. |
| 2026-12-09 | Final scaffold checks | `docker compose --env-file .env.example config --quiet`; `uv lock --check`; `git diff --check` | Compose interpolation, backend lockfile consistency and tracked-file whitespace checks passed. Node archive checksum matched official SHA-256 `2fc22187ff0f84142061112bb34fa8e1f5161172f0735b8aa98ba45917fa2369`. |
| 2026-12-09 | Schema metadata extension | `data/destinations.csv` header/row check; added SQLAlchemy models and initial Alembic revision | Retained string destination IDs and supplied fields; added provenance, location, estimate, season, soft-delete and snapshot fields. Ratings scale and unsupported CSV estimates remain pending. |
| 2026-12-09 | Schema milestone verification | `uv run pytest`; Ruff checks; `uv run alembic upgrade head --sql` (from `backend/`) | 8 tests passed; lint and formatting passed after import fixes; Alembic emitted PostgreSQL DDL offline. No live migration was run because the agent cannot access Docker. |
| 2026-12-09 | M1 destination catalog backend | Added searchable/filterable list and detail endpoints, typed response schemas, and PostgreSQL upsert importer for `data/destinations.csv`; Compose mounts source data read-only and README documents migration/import commands | Implemented on `feature/destination-catalog`; frontend and live database verification remain pending. |
| 2026-12-09 | Destination catalog verification | `uv run pytest`; Ruff check/format; `docker compose config --quiet`; `uv run alembic upgrade head --sql`; `git diff --check` | 20 backend tests passed; lint, formatting, Compose interpolation and offline PostgreSQL DDL passed. Parser validated 162 records; not imported into a live database. |
| 2026-12-09 | Destination browsing UI | `npm run test`; `npm run lint`; `npm run build` (from `frontend/`) | 4 frontend tests passed; lint and production build passed. The UI fetches real API results and includes list/detail, filters, pagination, provenance and loading/empty/error states; live API integration remains pending. |
| 2026-12-09 | Backend image download timeout fix | Docker build log showed `scipy==1.18.1` timing out at uv's default 30 seconds; separated uv installation into a cacheable Docker layer and set `UV_HTTP_TIMEOUT=600` for dependency sync | Dockerfile change is ready for retry; this environment cannot run the Docker daemon build. |
| 2026-12-09 | Account UI | Added registration/login dialog, API error handling, in-memory session token, `/auth/me` lookup and sign-out request | 8 frontend tests passed; lint and production build passed. UI tests mock API responses; live auth checks are pending. |
| 2026-12-09 | Backend auth and admin API | Added Argon2id/JWT auth, token-version migration, per-IP auth rate limit, safe database error responses, admin destination CRUD and trusted admin promotion CLI | 36 backend tests passed; Ruff and offline Alembic DDL passed. Live Docker migration, CSV import and HTTP checks await sudo Docker access. |
| 2026-12-09 | Backend Docker bootstrap | Added a container entrypoint that upgrades Alembic to head, imports the checked-in CSV (insert-only by default), then starts Uvicorn; documented the one-command Compose startup | Backend tests: 39 passed; Ruff, frontend tests (8), lint/build, Compose interpolation and offline PostgreSQL DDL passed. Shell syntax passed. Actual image/startup and live PostgreSQL checks remain unverified because this shell cannot access the Docker socket. |
| 2026-12-09 | Live Docker verification | Built both images and started PostgreSQL, backend and frontend; backend startup migrated the schema and imported the dataset; HTTP checks covered health, destination list/detail, register/login/me/logout/token revocation and admin list/create/update/soft-delete; removed all temporary test data | PostgreSQL contains 162 destinations; Alembic is at `20261209_02`; all three containers are running and the backend/frontend return HTTP 200. The frontend build context initially copied host `node_modules` with root ownership; added `frontend/.dockerignore`, rebuilt, and verified the permission fix. Clean shutdown was not tested. |
| 2026-12-09 | Stitch frontend redesign | Applied the TripSathi Stitch visual system to the shared styles, landing/catalog/detail/auth views; added Stitch hero and destination photography and connected hero search to the existing catalog API; corrected account copy to avoid claiming trip-saving behavior | Frontend tests: 9 passed; ESLint and Vite production build passed; `git diff --check` passed. Desktop/mobile rendering was not visually inspected against the live API. |
| 2026-12-09 | Email, phone and Google auth backend | Added E.164 phone identifiers, optional email/phone account fields, backward-compatible login identifier parsing, Google ID-token verification/account resolution, Compose client-ID configuration, migration `20261209_03`, API documentation and auth decisions | 52 backend tests passed; Ruff check/format, offline upgrade/downgrade SQL, Compose config and `git diff --check` passed. Live PostgreSQL applied `20261209_03`; HTTP smoke checks passed for register, email login, phone login, `/me` and logout revocation; the temporary account was deleted. Real Google sign-in remains unverified until a web OAuth client ID is configured. |
| 2026-12-09 | Phase 1 frontend completion and live stack retest | Added admin destination list/create/edit/deactivate screens, role-gated `#admin` route, phone registration/login fields, conditional Google Identity Services button and auth API handoff; fixed phone-only registration switching into login | Frontend: 13 tests passed, ESLint and Vite production build passed. Backend: 52 tests, Ruff and formatting passed. Rebuilt Compose services; database/backend healthy, frontend and API returned HTTP 200, catalog total remained 162 after PostgreSQL restart, and unauthenticated admin list returned 401. UI Google handoff uses a mocked credential; real Google OAuth and browser-based responsive visual review remain pending. |
| 2026-12-10 | Phase 2 backend milestone (FR2–FR5) | From backend: `uv run --frozen pytest -q`, `uv run --frozen ruff check .`, `uv run --frozen ruff format --check .`. Compose config, offline index build and authenticated HTTP checks used an isolated Compose project. | 70 backend tests passed. Ruff and formatting passed. The 162-row index had 7 tags and fingerprint `1f001e9d2acea27463a90c4596e323ed981583a32679bb93c604d311dee66474`. Synthetic end-to-end checks and restart results are recorded under M2. |
| 2026-12-10 | Phase 2 planning data and migration | Full CSV join, real-seed baseline regression, clean PostgreSQL startup and migration of the existing Docker database to `20261210_04` | 79 backend tests passed, both Ruff checks passed. Both databases had 162 cost estimates, 1,944 month rows, 62 suitable months and 7 April candidates. A replay preserved a deliberately cleared cost on the disposable database. [Data review](phase2-data.md) |
| 2026-12-10 | Phase 2 traveler experience and verification | `npm test`, `npm run lint`, `npm run build`; Playwright against an isolated Compose project; existing Compose stack rebuilt and HTTP-checked | 16 frontend tests passed, ESLint and Vite build passed. Verified login with entered preferences, seven ranked matches, the single budget relaxation, no July matches and the administrator update. Browser evidence is linked under M2. |
| 2026-12-10 | Optional recommendation month (FR2–FR5) | `uv run --frozen pytest -q`, Ruff lint/format, `npm test`, ESLint, Vite build, Docker Compose rebuild and authenticated Chromium checks | 84 backend and 17 frontend tests passed. A three-day trekking search at NPR 50,000 returned 161 matches with Any month, 7 with April and 161 after clearing it on desktop and mobile. Omitted and null API inputs returned identical results. Months 0 and 13 returned HTTP 422. |
| 2026-12-10 | Phase 3 routing and itinerary algorithm (FR7) | Backend pytest and Ruff, exhaustive reference on three synthetic schedules | The driving matrix preserves direction and unknown legs. Each feasible insertion respects the daily time limit, overnight handoff and total budget. Recorded fit gaps were 0.30, 0 and 0. |
| 2026-12-10 | Phase 3 selection, expenses, map and review (FR6–FR7, NFR3) | Backend pytest (104 passed), both Ruff checks, frontend Vitest (18 passed), ESLint, Vite production build and authenticated Docker/PostgreSQL checks | Verified complete, partial and infeasible trips. Chromium covered desktop, mobile and keyboard use. The successful two-day driving case used a synthetic provider. [Reproduction guide](phase3-itinerary.md) |
| 2026-12-10 | Phase 3 review update for named starting points (FR6, NFR3) | 106 backend tests and 19 frontend tests passed, with Ruff, ESLint and Vite build. Rebuilding the Nepal settlement extract reproduced the checked-in CSV byte for byte. | On the Docker preview, Chromium accepted a typed Kathmandu name, keyboard selection, ambiguous matches, recovery from a missing name and a catalog origin. The first frontend run exposed concatenated names in accessibility queries. An explicit text space fixed the accessible names and the suite passed. |
| 2026-12-11 | Phase 3 compatibility with merged optional-month and password changes | 122 backend tests and 20 frontend tests, Ruff, ESLint and Vite production build | A traveler may search with Any month, select ranked stops, then specify a month for the itinerary’s seasonal check. |
| 2026-12-11 | Phase 4 (FR8, FR9) | Alembic head `20261211_05`; `uv run --frozen pytest -q` with a live API and database, both Ruff checks, `npm test`, `npm run lint`, `npm run build`, Docker and desktop/mobile Playwright | 114 backend and 22 frontend tests passed. Concurrent requests saved one trip, another traveler could neither read nor delete it, zero and five persisted, and signed-in users reopened the reviewed plan after a database restart. Survey protocol approved before collection. |
| 2026-12-11 | Phase 4 branch integration | Rebuilt the isolated Compose stack after merging the updated Phase 3 branch. Ran the full backend suite against the live API and PostgreSQL, frontend tests, Ruff, ESLint and Vite build. | 130 backend tests and 23 frontend tests passed, including the flexible-month and password policy regressions. |
| 2026-12-12 | Profile and dashboard APIs | Migrated a disposable PostgreSQL stack to `20261212_06` and ran Alembic check, Ruff and live HTTP tests. | 144 backend tests passed, plus focused profile validation and Google account restrictions. Survey collection continues independently. |
| 2026-12-12 | Profile settings UI | Shared the recommendation fields and password policy with the account forms. | 28 frontend tests passed, including contact conflict, Google-only account, saved defaults, clearing and password confirmation. ESLint and production build passed. |
| 2026-12-12 | Admin dashboard and catalog | `uv run --frozen pytest -q` against Compose, `npm test`, `npm run lint`, `npm run build` and Playwright | 150 backend and 28 frontend tests passed. Tested search, form edits, creation, deactivation, active counts and the empty rating state. No survey responses were used. |

### Account and dashboard screen review

- Compared the TripSathi Stitch profile and dashboard with Chromium at 1366, 390 and 320 pixels. Profile navigation moves above the forms on mobile. Dashboard navigation moves above the metrics and the catalog rows stack. The dashboard, editor and profile fit all three widths without horizontal scrolling.
- Pressing Enter on Travel preferences followed by Tab focuses the minimum budget field. Enter on Destinations followed by Tab focuses catalog search. Enter submits the search and editing focuses the English name.
- A disposable traveler saved and cleared defaults, updated personal details, changed password and signed back in. A separate admin managed a disposable catalog entry. Live Google sign-in and anonymous survey scoring remain separate checks.

| 2026-12-12 | Road routing and map verification | Ran `docker compose up -d --wait` with the routing overlay, `uv run --frozen pytest -q` against an isolated API/database without routing, Ruff, `npm test`, lint, build and Playwright. | 152 backend and 31 frontend tests passed. The local OpenRouteService instance returned 319 points for Kathmandu to Shivapuri and 5,076 from Shivapuri to Chitwan. A separate directions error no longer prevents rendering a reachable later day. |

| 2026-12-12 | Explore itinerary generation | `npm test`, `npm run lint`, `npm run build`, Playwright against a fresh Compose stack with the private Nepal routing service | 34 frontend tests passed, including pagination, removing stops, the 20-stop limit, sign-in continuation, preference defaults and request validation. Ruff and all 153 backend tests passed against the isolated seeded API. |
