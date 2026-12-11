# TripSathi

TripSathi is Milan Dahal’s BIT final-year project for tourism discovery and trip planning in Nepal. Travelers can browse 162 destinations or enter their trip budget, days, interests and an optional travel month to get personalized recommendations. Each match shows its estimated cost and the interests that contributed to its score. Choosing a month adds a seasonal source. [Project progress and roadmap](docs/progress.md)

## Run locally with Docker

You need Git and a running Docker installation with `docker compose` (Docker Desktop or Docker Engine with the Compose plugin). Docker supplies Python, Node.js and PostgreSQL. On Linux, if your account uses `sudo` for Docker, prefix each `docker` command below with `sudo`.

### First-time setup

1. Clone the repository. If you already have a checkout, open a terminal in its root directory, alongside `compose.yaml`.

   ```bash
   git clone https://github.com/milandahal1000/TripSathi.git
   cd TripSathi
   ```

2. Create your local `.env` if you do not already have one.

   ```bash
   test -f .env || cp .env.example .env
   ```

   In `.env`, keep `POSTGRES_DB=tripsathi` and `POSTGRES_USER=tripsathi` for a fresh setup. Replace `POSTGRES_PASSWORD` with a random URL-safe value and `JWT_SECRET` with a separate random value of at least 32 bytes. Run `openssl rand -hex 32` twice to generate one value for each. Keep the same credentials when restarting an existing database.

   You can browse, register and get recommendations with both integration keys blank. Set `GOOGLE_CLIENT_ID` to enable Google sign-in or `ORS_API_KEY` to enable driving routes between itinerary stops. [Google sign-in setup](docs/authentication.md) · [Itinerary routing setup](docs/phase3-itinerary.md#routing-configuration-and-api)

3. Validate the configuration, build the images and start the app in the background.

   ```bash
   docker compose config --quiet
   docker compose up -d --build --wait
   docker compose ps
   ```

   The first build can take several minutes while dependencies download. The backend waits for PostgreSQL, runs migrations and imports the bundled catalog and planning data. On later starts, the importer preserves administrator edits. When ready, `database` and `backend` show `healthy`, and `frontend` is running.

4. Open the web app and search for **Ilam**. A fresh database includes **Ilam Tea Gardens**. [Web app on localhost:5173](http://localhost:5173) · [Ilam API record](http://localhost:8000/api/v1/destinations/D001) · [Interactive API docs](http://localhost:8000/docs)

   The API health check should return `{"status":"healthy","database":"available"}`.

   ```bash
   curl -fsS http://localhost:8000/api/v1/health
   ```

### Stop, restart and troubleshoot

- **Stop the app** with `docker compose down`. The named PostgreSQL volume keeps accounts and catalog data.
- **Start it again** from the same directory with `docker compose up -d --wait`. Add `--build` after pulling code changes.
- **If startup fails**, run `docker compose logs --tail=100 database backend`. If Compose reports a missing variable, check the `.env` alongside `compose.yaml` for the four required values in step 2.
- **If a port is busy**, change `FRONTEND_PORT` or `BACKEND_PORT` in `.env`. When changing the frontend port, also set `CORS_ORIGINS` to its new address (for example, `http://localhost:5174`). Run `docker compose up -d --wait` again and open the corresponding localhost URLs.

## Available features

| Area | What you can do |
| --- | --- |
| Destination catalog | Search by English or Nepali name, district, or province. Filter by province, interest tag, and budget tier. Open a destination to see travel details, sources, and verification status. |
| Recommendations | Enter total budget in NPR, days and interests. Choose a travel month or leave **Any month** selected. Sign in, view ranked matches and open **Why this destination?** to trace the budget, seasonal evidence and score. |
| Itinerary planning | Select ranked stops, set a start, time limit and daily allowance, then inspect the day-by-day plan, expenses, map and reasons for omitted stops. [Demo and API](docs/phase3-itinerary.md) |
| My trips and ratings | Save a complete or partial plan, reopen or delete it from My trips, and rate recommendations from 0 to 5 stars. [Phase 4 walkthrough](docs/phase4-traveler.md) |
| Traveler accounts | Register, sign in, and sign out with email and password in the web app. The API also accepts international phone numbers in E.164 format and supports Google ID tokens when a web OAuth client ID is configured. |
| Catalog administration | Administrators can create, edit, and deactivate destinations through `/api/v1/admin/destinations`. Deactivated records are hidden from public browsing. |

Access tokens expire after 30 minutes by default. Signing out revokes all outstanding tokens for that account. Live Google sign-in verification is pending. [Authentication API and configuration](docs/authentication.md)

## Catalog data and administration

The base catalog records budget tiers and typical stays. The planning CSV adds an estimated daily range in NPR for every destination. The recommender uses the high end of that range. Seasonal eligibility requires both a CSV Peak label and a destination-specific source. The initial pilot covers 12 destinations. [Catalog](data/destinations.csv) · [Planning data and verification queries](docs/phase2-data.md)

To refresh source fields after editing the CSV, explicitly request an update. This preserves the inactive status of destinations an administrator has removed.

```bash
docker compose exec backend /app/.venv/bin/python -m app.services.destinations.import_csv --update-existing
```

To grant administrator access, first register an account. From a trusted shell, replace the example email with that account’s email or E.164 phone number.

```bash
docker compose exec backend /app/.venv/bin/python -m app.services.auth.promote_admin admin@example.com
```

## Try the Phase 2 recommendations

Open the recommendations page, enter a maximum total budget of **NPR 50,000**, select **3 days**, **April** and **trekking**, then sign in and choose **Find destinations**. On the supplied seed, seven destinations qualify. Rara Lake ranks first with an estimated cost of NPR 46,500. With the same preferences and a cap of NPR 27,000, one destination qualifies after the single 20% increase. July returns an empty list with the reason. [Open recommendations locally](http://localhost:5173/#recommendations)

Use the access token from `POST /api/v1/auth/login` as the bearer token. For example, with that token in the shell variable `TRIPSATHI_TOKEN`, run the following request against the local stack.

```sh
curl -sS http://localhost:8000/api/v1/recommendations \
  -H "Authorization: Bearer $TRIPSATHI_TOKEN" -H "Content-Type: application/json" \
  -d '{"budget_min_npr":0,"budget_max_npr":50000,"trip_days":3,"travel_month":4,"interests":["trekking"]}'
```

For flexible dates, leave **Any month** selected in the form, or omit `travel_month` from the API request (explicit `null` also works). Budget filtering and interest ranking still apply. The response sets `season` and `month_source` to `null` and marks each result’s suitability as `not_evaluated`.

With a selected month, results require a sourced suitable month and include its evidence. In either mode, `candidates_before_budget` counts active destinations with a daily estimate that pass the requested seasonal filter, if any. The response also includes the original and effective budget caps, daily and total estimates, and tag contributions.

The backend stores the versioned tag index in its own Compose volume. To reproduce the index from active PostgreSQL records, run this command.

```sh
docker compose exec backend /app/.venv/bin/python -m app.services.recommendations.index
```

The single backend worker checks for changed tags or active IDs every five seconds. It writes the new index to a temporary file and replaces the previous one in one filesystem operation. Requests that find different catalog and index fingerprints return HTTP 503 until the refresh finishes. Costs and month evidence are read from PostgreSQL on each request.

## Evaluate the recommendations

Phase 5 includes an offline survey workflow for comparing TF-IDF with tag overlap on the same travelers and destinations. The guide includes the frozen catalog, commands to prepare a blinded sheet, and JSON/CSV scoring commands. [Phase 5 evaluation guide](docs/phase5-evaluation.md)

## Development checks

The React frontend uses Vite and Tailwind CSS. It calls a versioned FastAPI REST API under `/api/v1`. The backend uses SQLAlchemy and Alembic with PostgreSQL 17. [Implementation checklist](docs/progress.md)

For backend checks, use Python 3.11 or newer and `uv`. Run from the repository root.

```bash
cd backend
uv sync --frozen --all-groups
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

For frontend checks, use Node.js 24 and npm. Run from the repository root in a separate terminal.

```bash
cd frontend
npm ci
npm test
npm run lint
npm run build
```
