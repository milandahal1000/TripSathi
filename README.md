# TripSathi

TripSathi is a Nepal tourism recommendation and personalized trip-planning project. Its approved architecture is a React web client, a FastAPI modular monolith, PostgreSQL, and an offline content-based TF-IDF index. Recommendation and itinerary features will be introduced in later milestones.

## Local development

Requirements: Docker Engine with Compose, Python 3.11 or newer and `uv`. For frontend work outside containers, install Node.js 24 LTS and npm.

1. Copy `.env.example` to `.env`, change the local PostgreSQL password, and set `JWT_SECRET` to a unique random value of at least 32 bytes.
2. Start the services with `docker compose up --build` (use `sudo docker compose ...` if your account is not allowed to access the Docker socket). On backend startup, the container applies Alembic migrations and idempotently imports the bundled destination catalog before serving requests.
3. Open the frontend at <http://localhost:5173>, API health at <http://localhost:8000/api/v1/health>, and browse the catalog at <http://localhost:8000/api/v1/destinations>.

To run a migration or catalog import manually, use `docker compose exec backend /app/.venv/bin/alembic upgrade head` and `docker compose exec backend /app/.venv/bin/python -m app.services.destinations.import_csv` (prefix commands with `sudo` when needed). The import skips destination IDs already in the database by default; add `--update-existing` to refresh matching source fields.

Register the first account in the app, then grant administrator access from the trusted container shell when needed:

```bash
sudo docker compose exec backend /app/.venv/bin/python -m app.services.auth.promote_admin ADMIN_EMAIL
```

Access tokens expire after 30 minutes by default. Signing out increments the user's token version, immediately invalidating all of that user's outstanding tokens. The in-memory auth rate limit is per backend process (10 attempts per client per minute); use a shared limiter before scaling to multiple API workers.

The catalog importer validates all 162 CSV rows before writing and skips IDs already in the database by default. Add `--update-existing` to refresh matching source fields; it preserves soft-deleted status. Source-reported best months are retained as unverified notes, and missing costs or visit durations remain unknown.

The database volume is named `tripsathi_postgres_data`. Do not remove it unless you intend to delete the local database.

### Backend commands

From `backend/`:

```bash
uv sync --all-groups
uv run uvicorn app.main:app --reload
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run alembic upgrade head
```

### Frontend commands

From `frontend/`:

```bash
npm ci
npm run dev
npm run test
npm run lint
npm run build
```

The frontend includes destination search, filters, list and detail views, plus email-based registration/login forms connected to the API. The backend also supports E.164 phone credentials and Google Identity Services; configure `GOOGLE_CLIENT_ID` in `.env` to enable Google sign-in. See [docs/authentication.md](docs/authentication.md) for the request contract and verification behavior. The frontend does not present recommendations yet. The ratings table remains deferred until its scale is approved.
