# Phase 5 evaluation

## Study status

Collection has not started. There are zero consented profiles and zero judgments. Precision and NDCG have no observed values yet. The target is 20 consenting travelers, one anonymous profile each. The private star ratings in the app serve a different purpose. [Approved protocol](phase4-evaluation-protocol.md)

## Freeze used for collection

Use the committed public catalog snapshot for every participant. It contains the 162 active destinations' ranking inputs, including their tags, daily costs, and sourced suitable months. It was exported in a single read-only PostgreSQL repeatable-read transaction from a fresh, seeded Phase 5 stack. This matters because an administrator could change costs or seasonal eligibility without changing the tag index. SHA-256 of the full snapshot covers those changes too. [Catalog snapshot](../evaluation/catalog-v1.json)

| Item | Frozen value |
| --- | --- |
| Snapshot SHA-256 | `2f7a996a8e2b0561234c6803b6266b35e1fe73738980c50b6a0d6a4ae7f482d1` |
| Tag index format / fingerprint | v1 / `1f001e9d2acea27463a90c4596e323ed981583a32679bb93c604d311dee66474` |
| Ranker source SHA-256 | `06ed4eeee1abd4c7587da16ba451561f3c9ec554a7696ee892e3a32b8928ac38` |
| Candidate policy | Sourced suitable month and estimated trip cost within total maximum NPR. Increase the cap once by 20% when fewer than three qualify. |
| Order | TF-IDF cosine or count of distinct matched tags. Both break ties by ascending destination ID. |
| Judging pool | Union of both top tens. Shuffle sorted IDs using the anonymous UUID's hexadecimal form as the recorded per-profile seed. |

To reproduce the freeze, start a freshly seeded Compose stack from this revision. Run these commands from the repository root. Keep using the committed snapshot throughout this round of collection.

```bash
mkdir -p evaluation/private
docker compose exec -T backend /app/.venv/bin/python -m app.evaluation.snapshot > evaluation/private/rebuilt.json
sha256sum evaluation/{catalog-v1.json,private/rebuilt.json}
```

## Collect one survey

1. Explain to the traveler that this is a voluntary academic study of TripSathi's destination recommendations. Tell them you will report group results, they can skip any rating or withdraw, and their random profile code lets you locate their response for withdrawal. Ask for consent before recording their preferences. Keep names, emails and account IDs out of the study.
2. From the repository root, run the following once to set up the offline tools. Docker can stay stopped during collection and scoring.

   ```bash
   mkdir -p evaluation/private/packets
   cd backend
   uv sync --frozen
   ```

3. For each consenting traveler, generate a fresh anonymous code with `uv run --frozen python -c 'import uuid; print(uuid.uuid4())'`. Use the traveler’s own total NPR budget range, days, month (1–12), and interests. The survey protocol uses a month even though the public recommendation form supports flexible dates. Keep repeated interests when the traveler gives them. Under `evaluation/private/`, create `participant.json` with this structure. Replace every example value with the actual response and set `consented` to true only after consent.

   ```json
   {
     "profile_id": "<random UUID for this traveler>",
     "consented": false,
     "profile": {
       "budget_min_npr": 0, "budget_max_npr": 50000,
       "trip_days": 3, "travel_month": 4, "interests": ["trekking"]
     }
   }
   ```

4. From `backend/`, create the packet. The command prints the directory for this traveler and refuses to overwrite an existing packet. Each packet retains its own copy of the profile, snapshot hash and shuffle seed.

   ```bash
   uv run --frozen python -m app.evaluation.survey prepare \
     ../evaluation/private/participant.json ../evaluation/catalog-v1.json ../evaluation/private/packets
   ```

5. Show only that traveler's shuffled `sheet.csv`. Ask “How well does this destination fit the trip you described?” Enter a whole number from 0 (no fit) to 5 (excellent fit) in `stars`. Leave skipped answers blank. Keep the supplied row order, identifiers, and descriptions. If the sheet is empty, retain the packet so the report counts the empty pool. For a withdrawal, remove the participant's packet and any remaining input, sheet, or report copies containing their response. Regenerate the reports.

## Conduct the survey with Google Forms

**Part 1 — Trip preferences.** In a new Google Apps Script project, paste the form script into a blank script file, save, select `createTripSurvey`, and click **Run**. Authorize Forms access with the Google account that will own the study. The execution log contains the form **edit** link. Running the same function again in that project returns the existing draft. [Form script](../evaluation/google-forms.gs) · [Google Apps Script form service](https://developers.google.com/apps-script/reference/forms/form-app)

The form asks for consent first. Declining ends the survey before any trip questions. Consenting travelers enter their assigned random study code, travel month, trip days, lower and upper **whole-trip** budgets in NPR, and a comma-separated list of interests. Give each participant the UUID generated in the collection instructions above. Ask them to keep it for Part 2 or withdrawal.

Preview both consent paths. Check responder access using a signed-out browser before recruiting, since Google Workspace policies may limit the audience. The script creates an unpublished draft with email collection and response summaries off. When ready, publish the intake and share its **responder** link. Keep edit links with the researcher.

Read consented responses in Google Forms. Map the month to 1–12 and split interests on commas, preserving repeats. Use one profile per participant. Resolve duplicate codes or an inconsistent budget with the traveler before preparing their packet. Follow the existing `survey prepare` command above.

**Part 2 — Destination fit.** From the repository root, set `packet` to that traveler's actual prepared folder and run:

```bash
packet=evaluation/private/packets/YOUR-PARTICIPANT-UUID
python3 evaluation/google_rating_form.py "$packet" > "$packet/Ratings.gs"
```

In the same Apps Script project, add a separate script file for the generated function (or replace the previous traveler's generated function), paste `Ratings.gs`, save and run `createTravelerRatings`. Review the resulting draft. Publish its responder link only for the traveler whose code appears in its title. An empty pool needs no rating form.

Each place appears in the shuffled packet order with its name, tags and estimated whole-trip cost. The optional question is **“How well does this destination fit the trip you described?”** Its scale runs from **0 (no fit)** to **5 (excellent fit)**. Copy answers back into the original packet's `stars` column by destination ID. Preserve zeros and leave skipped ratings blank. If a participant withdraws, remove their Google Forms responses and private copies as well as their local packet before regenerating the report.

## Score and check coverage

From `backend/`, run the commands against the private packet directory. Keep synthetic rehearsals in a separate directory. The JSON includes profile counts, pool sizes, judgment coverage, frozen versions, per-profile scores and macro averages. The CSV contains one row per scored profile/ranker/cutoff and one per macro average. The private directory is ignored by Git.

```bash
uv run --frozen python -m app.evaluation.survey report \
  ../evaluation/catalog-v1.json ../evaluation/private/packets > ../evaluation/private/report.json
uv run --frozen python -m app.evaluation.survey report \
  ../evaluation/catalog-v1.json ../evaluation/private/packets --format csv > ../evaluation/private/scores.csv
```

Read the counts first. Judgment coverage is the number of rated profile–destination pairs divided by the number pooled. No pooled pairs gives undefined coverage (`null`). Empty pools and incomplete profiles stay visible among exclusions. Only fully judged, nonempty profiles contribute to the paired comparison.

At k = 3, 5 and 10, precision counts stars ≥3 in the first k positions and divides by k even for a short list. NDCG uses gain `2^stars − 1`, discount `1/log2(rank + 1)` and the same ideal ordering of the judged pool for both rankers. An all-zero ideal gives zero and is counted explicitly. Each completed profile has equal weight in the macro average. Pooled judgments measure performance on the destinations surfaced by either ranker. They cannot establish relevance across the entire catalog.

To verify the calculations on labeled synthetic fixtures, run `uv run --frozen pytest -q tests/test_evaluation.py` in `backend/`. The tests cover a hand-calculated short ranking, differing top tens, missing and zero ratings, incomplete/empty profiles and macro averaging.

## Recommendation API latency

On 11 December 2026 the local Docker stack ran one FastAPI worker (Python 3.12.16) and PostgreSQL 17.12 on CachyOS Linux 7.3.8, an Intel Core i5-1135G7 with 8 logical CPUs and 7.5 GiB RAM. Other local Compose projects were running. The catalog contained 162 active destinations with the index fingerprint above. The HTTP client ran on the same host and read each response in full. Each warm batch alternated the same three-day, NPR 50,000 trekking profile between flexible dates (161 results) and April (7 results). These workload profiles are synthetic. The timings are observed. [Raw request samples](../evaluation/results/phase5-local-latency.json)

| Condition | Requests | Median | p95 | Maximum | Requests over 3 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| First recommendation after fresh backend startup, flexible dates | 1 | 52.6 ms | — | 52.6 ms | 0 |
| Warm, 1 client | 100 | 21.5 ms | 34.4 ms | 38.4 ms | 0 |
| Warm, 4 concurrent clients | 100 | 87.0 ms | 117.1 ms | 157.2 ms | 0 |

All 201 requests returned successfully and met the three-second target in this run. The first request used an initialized database and a ready index. Startup, sign-in and response JSON parsing are outside the timed interval. p95 is the nearest-rank 95th percentile within each batch. Internet latency, production traffic and larger catalogs need their own measurements.

To reproduce, use a local seeded stack with the same catalog. Sign in with a disposable traveler using the authentication endpoint in the local API docs, then paste the returned access token at the hidden prompt. Run from the repository root in Bash. For a first-request measurement, start a fresh backend and send no recommendation requests before the benchmark.

```bash
mkdir -p evaluation/private
read -rsp 'Local traveler access token: ' TRIPSATHI_TOKEN
echo
export TRIPSATHI_TOKEN
python3 evaluation/benchmark_latency.py --api http://localhost:8000/api/v1 \
  --requests 100 --concurrency 1 4 > evaluation/private/latency.json
unset TRIPSATHI_TOKEN
```

## Integration checks

Two independent freezes of the seeded catalog produced the same snapshot bytes. The offline ranking response matched the authenticated API for all twelve months using a three-day NPR 50,000 profile with trekking twice and culture once. With `TRIPSATHI_TEST_API` and `DATABASE_URL` pointed at the isolated seeded stack, `uv run --frozen pytest -q` passed 143 backend tests, including authorization, admin role enforcement, routing outage handling and cross-user saved trips. Ruff lint and formatting passed. The optional admin evaluation view is deferred while the survey is pending.
