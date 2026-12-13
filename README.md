# TripSathi

TripSathi helps travelers compare ten destinations in Nepal from a Kathmandu starting point. Choose a destination directly or enter your interests and an optional English note to get up to three recommendations. Compare AI matches with shared interests, explore local activities and check source-linked prices.

**Phase 3 is complete.** TripSathi reviews trip requests and shows individual rates. Day-by-day itineraries and calculated group costs are planned for Phase 4. See the [project backlog](#backlog).

## Quick start

Use Docker with Compose v2 or later, uv, Node.js 24 or 26 and npm. The backend pins Python 3.12 in `.python-version`. uv can install it on first use. Run the commands in a Linux or macOS shell.

### 1. Get the project

If you already have a checkout, open its root directory and skip the clone.

```sh
git clone https://github.com/milandahal1000/tripsathiv2.git
cd tripsathiv2
```

### 2. Set up the database and dependencies once

If you don't have a local `.env`, run `cp .env.example .env`. Replace both password placeholders with distinct random values before starting PostgreSQL. Run `openssl rand -hex 24` twice to generate them. Keep `.env` private and out of Git.

Run this block from the repository root. It installs the FastAPI backend and React frontend, applies the database migrations, loads the catalog and prepares the recommendation model. It finishes back at the repository root.

```sh
docker compose up --wait db

cd backend
uv venv
uv pip install -r requirements.txt
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python seed.py
uv run python minilm.py

cd ../frontend
npm ci
cd ..
```

The model setup downloads about 91 MB from Hugging Face and verifies both files. Later runs reuse the local copy. If you skip `uv run python minilm.py`, the planner offers shared-interest matching only. The checked-in catalog works without the original spreadsheet.

### 3. Run the app

Open two terminals at the repository root. Use these same commands whenever you restart TripSathi.

**Terminal 1** starts PostgreSQL and FastAPI.

```sh
docker compose up --wait db
cd backend
uv run --env-file ../.env uvicorn main:app --host 127.0.0.1 --port 8000
```

**Terminal 2** starts Vite.

```sh
cd frontend
npm run dev
```

Open [TripSathi](http://127.0.0.1:5173/). On the [system status page](http://127.0.0.1:5173/status), confirm that FastAPI shows **Reachable** and PostgreSQL shows **Connected**.

If the default ports are busy, use `--port 8001` in the Uvicorn command and replace `npm run dev` with `TRIPSATHI_API=http://127.0.0.1:8001 npm run dev -- --port 5174`. Open [the planner on port 5174](http://127.0.0.1:5174/) or [its status page](http://127.0.0.1:5174/status).

To stop the app, press Ctrl+C in both terminals and run `docker compose down` at the repository root. This keeps the database volume. PostgreSQL reads the initial passwords only when it creates the database. Editing `.env` alone won't rotate existing passwords.

## Try a recommendation

1. From the home page, choose **Plan a trip**. Start in Kathmandu with three days, select **Group**, and enter four travelers and a total budget of NPR 60,000. Select **Nature** and **Wildlife**.
2. Select **Find destinations**. Switch between **AI match** and **Shared interests**. In the seeded catalog, Chitwan should appear first in both lists with a riverfront walk and a jeep safari.
3. Select **Plan this trip** on the Chitwan card, or open its title to see details and select **Choose this destination**. Check that the review shows four travelers and NPR 60,000 total. **Edit trip** should retain your inputs.

## Phase 1 catalog

For an existing Phase 0 installation, start the database and run these commands from the repository root.

```sh
cd backend
uv pip install -r requirements.txt
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python seed.py
```

To import the original workbook directly, run `uv run --env-file ../.env python seed.py --workbook "../TripSathi Nepal Travel Data.xlsx"` from `backend`. To compare the original to the snapshot, run `uv run python workbook.py "../TripSathi Nepal Travel Data.xlsx" | diff - data/catalog.json`.

The migration and seed commands use the local database administrator. FastAPI connects as the read-only application role. Seeding validates the complete input before writing, inserts missing IDs in one transaction and leaves existing records untouched. Corrections to existing IDs require a reviewed database change. Rerunning the seed will neither apply replacements nor delete old records.

- [All destinations](http://127.0.0.1:8000/api/destinations) lists profiles, interests, access notes and sources.
- [Charikot](http://127.0.0.1:8000/api/destinations/D01) and [Chitwan](http://127.0.0.1:8000/api/destinations/D02) show the detail response with activities, nearby places, transport legs, stays and meals.
- [Catalog notes](docs/catalog.md) explain price units, missing charges and timing gaps for the demo routes.

## Phase 2 trip requests

If upgrading from Phase 1, run `npm ci` in `frontend` and restart both servers. The existing catalog needs no migration.

- Start in Kathmandu, the only seeded origin. Enter a duration of 1–30 days, 1–20 travelers, a whole-party budget of NPR 1–10,000,000 and at least one interest. The optional note accepts up to 300 characters.
- `POST /api/trip-requests/validate` checks the request and outbound route availability. Without a destination it returns eligible catalog IDs in catalog order. With a destination it also warns if a separate return route is missing. The API omits the note from responses. Refreshing clears the draft.
- The review shows the entered budget. Destination pages list individual prices and missing quotes. Schedule feasibility and calculated trip costs come in Phase 4.
- Photos, fonts and icons are served locally. See [photo credits](frontend/public/credits.html) and [font and icon licenses](frontend/public/licenses.txt).

### Browser checks

1. Follow the [recommendation demo](#try-a-recommendation). You can also find Chitwan by searching for Sauraha under **All destinations**.
2. Start over and open Charikot directly from the home page. Select **Choose this destination**, then choose one day, **Solo**, NPR 9,000 and **Hiking**. Select **Review trip** and check the solo request.
3. Try a zero budget and a request without interests. Both should prevent submission. Open [an unavailable destination](http://127.0.0.1:5173/#destinations/D99) and check that you can return to the catalog.

Both flows passed in Chromium against the seeded database. Additional checks covered keyboard navigation, layouts from 320 to 1440 pixels, all ten detail pages, a missing return route, empty results and recovery from a simulated catalog outage.

## Phase 3 recommendations

To upgrade an existing checkout, run `uv pip install -r requirements.txt` and `uv run python minilm.py` from `backend`, then restart FastAPI. No database migration is needed. The API never downloads weights during a request. Without verified files, it shows the shared-interest results with an offline notice.

Try an English note about boating and ziplining with **Nature** and **Adventure** to compare the two ranking methods. Choosing a result uses the same review as choosing directly.

- `POST /api/recommendations` accepts a trip without a selected destination. Both methods score the same destinations with outbound routes from Kathmandu. Time and cost feasibility remain unchecked until the itinerary builder is available.
- [Sentence-BERT MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) runs locally on CPU with ONNX Runtime. The tokenizer truncates at 256 tokens. The model averages unpadded token embeddings and normalizes the resulting 384-dimensional vectors for cosine similarity.
- Each server process precomputes catalog vectors at startup using the name, description, tags and distinct activity names. A change to the input text triggers a fresh embedding on the next request. The model revision has its own local directory and each model instance has its own cache. The service encodes the selected interests and optional English note per request without storing the note or its vector.
- The baseline counts shared destination tags. Both methods break ties by destination ID. The API returns both full rankings. The browser shows up to three picks, hiding zero-overlap baseline entries. The cards show catalog evidence for the trip, without assigning individual words a model score.

### Reference cases

[Six synthetic traveler profiles](backend/data/reference_profiles.json) include a hand-assigned grade for every destination. A grade of 2 means a strong fit for the stated experience, 1 a partial fit and 0 little or no support in the catalog. These grades describe interest fit only. They are fixtures for repeatable testing. Independent traveler judgments and the final Precision@3 and nDCG@3 comparison remain open.

The live model and PostgreSQL check scored all ten destinations for each profile. With the seeded catalog, both methods ranked Chitwan first for the wildlife group. For the lakeside profile, AI ranked Pokhara first while the tag tie put Chitwan first. Chromium checks covered switching methods, editing the trip, choosing a recommendation, the offline notice and mobile layouts.

## Verification

Run the tests and production build from the repository root after installing dependencies.

```sh
cd backend
uv run --env-file ../.env python -m pytest -q
uv run --env-file ../.env python -m pytest -q integration_catalog.py
# Requires the local MiniLM files and seeded PostgreSQL
uv run --env-file ../.env python -m pytest -qs integration_recommendations.py

cd ../frontend
npm run build
cd ..
```

The health tests use in-memory SQLite and simulate a connection failure. Catalog integration tests require the local migrated and seeded database. They exercise repeat imports in a temporary schema and read the live catalog through FastAPI.

### Check the running services

With all three services running, request the health endpoint through Vite. Use port 5174 if you chose the alternate ports.

```sh
curl --fail --show-error http://127.0.0.1:5173/api/health
```

Expect HTTP 200 and `{"api":"ok","database":"ok"}`. FastAPI runs `SELECT 1` through SQLAlchemy and psycopg on every check. If the database is unavailable the API returns HTTP 503 with `{"api":"ok","database":"unavailable"}`. If FastAPI is unreachable, the page reports PostgreSQL as **Not checked**.

- Vite proxies `/api` to FastAPI on loopback port 8000. The browser uses the same origin and needs no database credentials or cross-origin access.
- Compose exposes PostgreSQL on loopback port 55432. It initializes a separate non-superuser login named `tripsathi` for the application. The database health check uses that login.
- If the database fails to start, check `docker compose ps` and `docker compose logs db`. If the page cannot reach FastAPI, try [the direct endpoint](http://127.0.0.1:8000/api/health) to isolate the proxy.

### Phase 0 check record

A clean copy passed dependency installation, both API tests and the production build. With a fresh PostgreSQL volume, the browser showed FastAPI as **Reachable** and PostgreSQL as **Connected**. The health request through Vite returned HTTP 200. Separate simulated checks covered outages and recovery.

## Backlog

| Phase | Task | Acceptance check | Status |
| --- | --- | --- | --- |
| 0 | Local setup and health page | A fresh checkout starts and the page confirms the API and a live PostgreSQL query | Complete |
| 1 | Migrate and import the travel workbook | Two seed runs produce 10 unique destinations with source-linked records and documented route gaps | Complete |
| 2 | Trip form and browsing | A valid request can select Charikot or Chitwan from the catalog | Complete |
| 3 | Semantic and tag recommendations | Both rankers score the same profiles and the page explains recommendations | Complete |
| 4 | Itineraries and party costs | Solo and group plans account for capacity and flag missing charges | Pending |
| 5 | Nearby stops and budget fallback | Charikot offers both revision choices and cheaper options precede alternative destinations | Pending |
| 6 | Testing, security and evaluation | Checks and defense cases pass and measured Precision@3 and nDCG@3 are recorded | Pending |
| 7 | Defense preparation | The documented walkthrough works after a clean restart with prepared data and model | Pending |
