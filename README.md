# TripSathi

TripSathi is a Nepal tourism recommendation and personalized trip-planning project. Its approved architecture is a React web client, a FastAPI modular monolith, PostgreSQL, and an offline content-based TF-IDF index. Recommendation and itinerary features will be introduced in later milestones.

## Local development

Requirements: Docker Engine with Compose, Python 3.11 or newer and `uv`. For frontend work outside containers, install Node.js 24 LTS and npm.

1. Copy `.env.example` to `.env` and change the local PostgreSQL password.
2. Start the services with `docker compose up --build` (use `sudo docker compose ...` if your account is not allowed to access the Docker socket).
3. Apply the initial database schema with `docker compose exec backend /app/.venv/bin/alembic upgrade head` (prefix with `sudo` when needed).
4. Import the bundled destination catalog with `docker compose exec backend /app/.venv/bin/python -m app.services.destinations.import_csv` (prefix with `sudo` when needed).
5. Open the frontend at <http://localhost:5173>, API health at <http://localhost:8000/api/v1/health>, and browse the catalog at <http://localhost:8000/api/v1/destinations>.

The catalog importer validates the CSV and skips IDs already in the database by default. Add `--update-existing` to refresh matching source fields; it preserves soft-deleted status. Source-reported best months are retained as unverified notes, and missing costs or visit durations remain unknown.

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

The frontend includes destination search, filters, list and detail views, plus registration/login forms. Catalog views are connected to the API; account forms are ready for the auth endpoints, which are the next backend increment. They show API errors until those routes exist and do not report a successful sign-in without a server response. The frontend does not present recommendations yet. The initial migration covers the reconciled core tables; the ratings table remains deferred until its scale is approved.
