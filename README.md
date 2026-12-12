# TripSathi

TripSathi is Milan Dahal’s BIT final-year project for tourism discovery and trip planning in Nepal. Travelers can browse 162 destinations or enter their trip budget, days, interests and an optional travel month to get personalized recommendations. Each match shows its estimated cost and the interests that contributed to its score. Choosing a month adds a seasonal source. [Project progress and roadmap](docs/progress.md)

[Setup](#first-time-setup) · [Backend](#run-the-backend) · [Frontend](#run-the-frontend) · [Screenshots](#screenshots) · [Troubleshooting](#troubleshooting)

## Run locally with Docker

Install Git and either Docker Desktop or Docker Engine with the Compose plugin. Start Docker. The commands below use a Bash terminal and Compose with `--wait` support. On Linux, prefix Docker commands with `sudo` if your account requires it.

| Service | Runtime supplied by Docker | Local address |
| --- | --- | --- |
| Frontend | React and Vite on Node.js 24 | [TripSathi](http://localhost:5173) |
| Backend | FastAPI on Python 3.12 | [API docs](http://localhost:8000/docs) · [Health](http://localhost:8000/api/v1/health) |
| Database | PostgreSQL 17 | `database:5432` inside the Compose network |

### First-time setup

1. Check that Docker is running and Compose is installed.

   ```bash
   docker info
   docker compose version
   ```

2. Clone the project, or open your existing checkout in the directory containing `compose.yaml`. Run the remaining commands from that directory unless a step changes directories.

   ```bash
   git clone https://github.com/milandahal1000/TripSathi.git
   cd TripSathi
   ```

3. Create the root `.env` file if it is missing. For a new installation, generate **two different random values** with OpenSSL.

   ```bash
   test -f .env || cp .env.example .env
   openssl rand -hex 32
   openssl rand -hex 32
   ```

4. Open `.env` in a text editor. Paste the first generated value after `POSTGRES_PASSWORD=` and the second after `JWT_SECRET=`. Save the file. Keep these secrets private and reuse the database credentials on subsequent starts.

   | Setting | Value for local development |
   | --- | --- |
   | `POSTGRES_DB`, `POSTGRES_USER` | Keep both as `tripsathi` for a fresh database. |
   | `POSTGRES_PASSWORD` | Use the first random value. Hexadecimal characters work in the database URL. |
   | `JWT_SECRET` | Use the second random value. The API requires at least 32 bytes and rejects the template placeholder. |
   | `FRONTEND_PORT`, `BACKEND_PORT`, `CORS_ORIGINS` | Keep `5173`, `8000` and `http://localhost:5173` for the URLs in this guide. |

   Email or phone sign-in, recommendations and the single-stop demo below work with the optional keys blank. Set `GOOGLE_CLIENT_ID` for Google sign-in. For driving routes, [run OpenRouteService locally with Nepal road data](docs/phase3-itinerary.md#local-routing-without-an-api-key) or set `ORS_API_KEY` for hosted routing. [Authentication setup](docs/authentication.md) · [Routing setup](docs/phase3-itinerary.md#routing-configuration-and-api)

### Start everything together

For the quickest start, validate the configuration and launch all three services in the background.

```bash
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
```

The first build downloads the Python and JavaScript dependencies and can take several minutes. Once `database` and `backend` are healthy and `frontend` is running, [check the app](#verify-the-app). To start services individually, follow the next two sections.

### Run the backend

1. From the project root, start PostgreSQL and wait for it to accept connections.

   ```bash
   docker compose config --quiet
   docker compose up -d --wait database
   ```

2. Build and start FastAPI. The backend runs Alembic migrations, imports the catalog and applies cost and seasonal data. Its background worker prepares the recommendation index. Later starts preserve administrator edits.

   ```bash
   docker compose up -d --build --wait backend
   docker compose ps
   ```

3. Confirm that FastAPI can query PostgreSQL and that the catalog loaded. The first request should return `{"status":"healthy","database":"available"}`. The second should return the **Ilam Tea Gardens** record.

   ```bash
   curl -fsS http://localhost:8000/api/v1/health
   curl -fsS http://localhost:8000/api/v1/destinations/D001
   ```

   You can also try endpoints in the [interactive API docs](http://localhost:8000/docs). After editing backend code, rerun the backend build command in step 2.

### Run the frontend

Choose one way to run Vite on port 5173. Keep the database and backend running for both options.

**With Docker**, run the following from the project root. Compose supplies the API address and mounts the frontend source so Vite can reload edits.

```bash
docker compose up -d --build --wait frontend
docker compose ps
```

**With local Node.js 24 and npm**, stop the containerized frontend if you started it earlier. Install dependencies from the lockfile and start Vite in the foreground.

```bash
docker compose stop frontend
cd frontend
npm ci
npm run dev -- --port 5173 --strictPort
```

Keep this terminal open. Vite calls `http://localhost:8000/api/v1` by default. If the API runs on another port, set `VITE_API_BASE_URL` before starting Vite, for example `VITE_API_BASE_URL=http://localhost:8001/api/v1 npm run dev`. For local Google sign-in, also export `VITE_GOOGLE_CLIENT_ID` with the same web client ID used by the backend.

### Verify the app

1. Open [TripSathi](http://localhost:5173), search for **Ilam** and open **Ilam Tea Gardens**. A fresh installation has 162 destinations.
2. Choose **Sign in → Create an account**. Enter a name and email or international phone number. Use an 8–128 character password with an uppercase letter, a number and a special character. Sign in with the new account.
3. Open [Recommendations](http://localhost:5173/#recommendations). Set a maximum of **NPR 50,000**, **3 days**, **April** and **trekking**. Select **Find destinations**. The seeded catalog returns seven matches, with Rara Lake first.
4. Select **Include in itinerary** for Rara Lake, then **Plan selected stops**. Choose **Rara Lake, Mugu** as the starting point, enter **90** visit minutes and a **NPR 2,500** daily allowance. Select **Generate itinerary**. This example starts at the destination, so it needs no driving route.

## Screenshots

**Destination search** — Start with a place name or browse the Nepal catalog.

![TripSathi homepage with the Nepal destination search box and recommendations link](docs/screenshots/home.jpg)

**April trekking results** — Expand **Why this destination?** to see how the budget, month and interests affected each match.

![Seven matches with Rara Lake selected and cost and interest explanations expanded for the first two results](docs/screenshots/recommendations.jpg)

**Generated itinerary** — The planner uses the daily allowance entered in step 4. Three days at NPR 2,500 give an estimated total of NPR 7,500. The earlier recommendation estimate uses the catalog’s daily cost range.

![Three-day plan with a 90-minute Rara Lake visit on day one, an expense summary and an OpenStreetMap marker](docs/screenshots/itinerary.jpg)

## Stop and restart

If you started Vite with npm, press **Ctrl+C** in its terminal. Run Compose commands from the project root.

```bash
docker compose down
```

The named PostgreSQL volume keeps accounts and catalog data. To restart the full stack, run `docker compose up -d --wait`. After pulling code changes, add `--build`. To keep using local npm, start just the API and its database with `docker compose up -d --wait backend`, then repeat the local Vite command.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Compose reports a missing variable | Check that `.env` sits beside `compose.yaml`, fill all four required database and JWT settings, then run `docker compose config --quiet`. |
| A service fails to start | Run `docker compose logs --tail=100 database backend frontend`. Check the first error for the failing service. |
| Port 5173 or 8000 is busy | Change `FRONTEND_PORT` or `BACKEND_PORT` in `.env`. Match `CORS_ORIGINS` to the web address, for example `http://localhost:5174`. Reapply with `docker compose up -d --wait`. Use the new ports in the browser and any local Vite commands. |
| The site loads but requests fail | Open the [API health endpoint](http://localhost:8000/api/v1/health). Check the API port, the `/api/v1` suffix and that the exact browser origin appears in `CORS_ORIGINS`. |

## Available features

| Area | What you can do |
| --- | --- |
| Destination catalog | Search by English or Nepali name, district, or province. Filter by province, interest tag, and budget tier. Open a destination to see travel details, sources, and verification status. |
| Recommendations | Enter total budget in NPR, days and interests. Choose a travel month or leave **Any month** selected. Sign in, view ranked matches and open **Why this destination?** to trace the budget, seasonal evidence and score. |
| Itinerary planning | Select stops from Explore or recommendations, set a start, time limit and daily allowance, then inspect the day-by-day plan, expenses, map and reasons for omitted stops. [Demo and API](docs/phase3-itinerary.md) |
| My trips and ratings | Save a complete or partial plan, reopen or delete it from My trips, and rate recommendations from 0 to 5 stars. [Phase 4 walkthrough](docs/phase4-traveler.md) |
| Traveler accounts | Register, sign in, and sign out with email and password in the web app. The API also accepts international phone numbers in E.164 format and supports Google ID tokens when a web OAuth client ID is configured. |
| Catalog administration | Administrators can create, edit, and deactivate destinations through `/api/v1/admin/destinations`. Deactivated records are hidden from public browsing. |

Access tokens expire after 30 minutes by default. Signing out revokes all outstanding tokens for that account. Live Google sign-in verification is pending. [Authentication API and configuration](docs/authentication.md)

## Plan a trip from Explore

1. Open [Explore destinations](http://localhost:5173/#destinations). Choose **Start trip here** on a card or type a starting point later.
2. Select **Itinerary stops** and use **Add to itinerary** on destination cards or detail pages. Your choices stay selected across searches and pages. Use the × beside a name to remove it.
3. Choose **Plan itinerary** and sign in if prompted. Review the trip length, total budget in NPR, travel month, interests, starting point, daily allowance and time at each stop.
4. Choose **Generate itinerary**. Review the road map, day-by-day schedule and any unscheduled stops. Select **Save trip** to keep the plan in My trips.

The catalog currently has 12 destinations with corroborated travel months. Other places with coordinates can serve as starting points. A visit must fit the selected month, budget, driving route and time limit. [Planning rules and routing setup](docs/phase3-itinerary.md)

## Profile and settings

Sign in and open [Profile](http://localhost:5173/#profile) to edit your name and login details. Enter your current password to change an email or phone number. A linked Google email stays read-only. Changing your password signs you out everywhere.

Under **Travel preferences**, save the total trip budget range in NPR, trip length, optional month and interests. The next recommendation search starts with those values. You can override them for a single search or clear the saved defaults on your profile.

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

Sign in again and open [Dashboard](http://localhost:5173/#admin). The overview shows account and destination counts, saved trips, in-app star ratings, popular stops and active destinations by province. Search the catalog by English or Nepali name, ID, district or province. Deactivating a place hides it from travelers while retaining saved trip history.

## Try the Phase 2 recommendations

In the [April trekking example](#verify-the-app), Rara Lake ranks first with an estimated cost of NPR 46,500. With the same preferences and a cap of NPR 27,000, one destination qualifies after the single 20% increase. July returns an empty list with the reason. [Open recommendations locally](http://localhost:5173/#recommendations)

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
