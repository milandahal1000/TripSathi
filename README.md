# TripSathi

TripSathi is Milan Dahal’s BIT final-year project for tourism discovery and trip planning in Nepal. Travelers can browse 162 destinations or enter their trip budget, days, month and interests to get personalized recommendations. Each match shows its estimated cost, seasonal source and the interests that contributed to its score. [Project progress and roadmap](docs/progress.md)

## Run locally with Docker

Install Docker Engine with the Compose plugin. Run these commands from the repository root.

1. On first setup, copy the environment template.

   ```bash
   cp .env.example .env
   ```

2. Edit `.env`. Choose a random, URL-safe `POSTGRES_PASSWORD` and set `JWT_SECRET` to a separate random secret of at least 32 bytes. You can run `openssl rand -hex 32` twice to generate the two values. Leave `GOOGLE_CLIENT_ID` blank for local email or phone authentication.
3. Build and start the services, then check their status.

   ```bash
   docker compose up --build -d
   docker compose ps
   ```

   If your account needs administrator privileges to access Docker, prefix the Compose commands with `sudo`. The backend waits for PostgreSQL, runs migrations, imports the catalog, and applies the planning data once per destination. This also upgrades an existing catalog and preserves administrator edits.

4. Open the [TripSathi web app](http://localhost:5173) and search for **Ilam**. For an API check, open the [database health endpoint](http://localhost:8000/api/v1/health), [Ilam Tea Gardens record](http://localhost:8000/api/v1/destinations/D001), or [interactive API documentation](http://localhost:8000/docs).

Use `docker compose logs -f backend` to follow migration and import logs. Stop the services with `docker compose down`. PostgreSQL keeps the catalog and accounts in a named volume between runs.

## Available features

| Area | What you can do |
| --- | --- |
| Destination catalog | Search by English or Nepali name, district, or province. Filter by province, interest tag, and budget tier. Open a destination to see travel details, sources, and verification status. |
| Recommendations | Enter total budget in NPR, days, month and interests. Sign in, view ranked matches and open **Why this destination?** to trace the budget, seasonal evidence and score. |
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

The response includes the season, original and effective total budget caps, and ranked destinations with daily and total estimates, month sources and tag contributions. A zero `destinations_with_cost_and_suitable_month` means the catalog lacks the necessary evidence for that month.

The backend stores the versioned tag index in its own Compose volume. To reproduce the index from active PostgreSQL records, run this command.

```sh
docker compose exec backend /app/.venv/bin/python -m app.services.recommendations.index
```

The single backend worker checks for changed tags or active IDs every five seconds. It writes the new index to a temporary file and replaces the previous one in one filesystem operation. Requests that find different catalog and index fingerprints return HTTP 503 until the refresh finishes. Costs and month evidence are read from PostgreSQL on each request.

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
