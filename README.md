# TripSathi

TripSathi is a Nepal tourism recommendation and personalized trip-planning project. Its approved architecture is a React web client, a FastAPI modular monolith, PostgreSQL, and an offline content-based TF-IDF index. Recommendation and itinerary features will be introduced in later milestones.

## Local development

Requirements: Docker Engine with Compose, Python 3.11 or newer and `uv`. For frontend work outside containers, install Node.js 24 LTS and npm.

1. Copy `.env.example` to `.env` and change the local PostgreSQL password.
2. Start the services with `docker compose up --build` (use `sudo docker compose ...` if your account is not allowed to access the Docker socket).
3. Apply the initial database schema with `docker compose exec backend /app/.venv/bin/alembic upgrade head` (prefix with `sudo` when needed).
4. Open the frontend at <http://localhost:5173> and API health at <http://localhost:8000/api/v1/health>.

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

The current frontend is only a responsive shell. It does not present sample recommendations or claim that the not-yet-connected catalog is available. Database migrations will be added after the proposal ERD and implementation fields are reconciled.
