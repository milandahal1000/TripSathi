# tripsathiv2

TripSathi is a Nepal trip planner. Phase 0 provides a local status page to check the React and TypeScript frontend, FastAPI and PostgreSQL before catalog work starts.

## First run

Use Docker with Compose v2 or later, uv, Node.js 24 or 26 and npm. Run the commands from the repository root in a Linux or macOS shell. The backend pins Python 3.12 in `.python-version`. uv can install it on the first run.

1. If you don't already have a local `.env`, run `cp .env.example .env`. Replace both placeholders with distinct random passwords before starting PostgreSQL. You can generate each with `openssl rand -hex 24`. Keep this file private and out of Git.
2. Start PostgreSQL and install the dependencies.

```sh
docker compose up --wait db
(cd backend && uv venv && uv pip install -r requirements.txt)
(cd frontend && npm ci)
```

3. Start FastAPI in one terminal.

```sh
cd backend
uv run --env-file ../.env uvicorn main:app --host 127.0.0.1 --port 8000
```

4. Start Vite in another terminal.

```sh
cd frontend
npm run dev
```

Open [TripSathi](http://127.0.0.1:5173/). Confirm that FastAPI shows **Reachable** and PostgreSQL shows **Connected**. Use **Check again** after restarting a service.

For later starts, run `docker compose up --wait db` and repeat steps 3 and 4. Stop the development servers with Ctrl+C and run `docker compose down` at the repository root. This keeps the database volume. PostgreSQL reads the initial passwords on first initialization only. Changing the file alone won't rotate an existing database password.

## Verification

Run the tests and production build from the repository root after installing dependencies.

```sh
(cd backend && uv run --env-file ../.env python -m pytest -q)
(cd frontend && npm run build)
```

The backend tests run a query against in-memory SQLite and simulate a connection failure. To check the live stack with all three services running, request the endpoint through Vite.

```sh
curl --fail --show-error http://127.0.0.1:5173/api/health
```

Expect HTTP 200 and `{"api":"ok","database":"ok"}`. FastAPI runs `SELECT 1` through SQLAlchemy and psycopg on every check. If the database is unavailable the API returns HTTP 503 with `{"api":"ok","database":"unavailable"}`. If FastAPI is unreachable, the page reports PostgreSQL as **Not checked**.

- Vite proxies `/api` to FastAPI on loopback port 8000. The browser uses the same origin and needs no database credentials or cross-origin access.
- Compose exposes PostgreSQL on loopback port 55432. It initializes a separate non-superuser login named `tripsathi` for the application. The database health check uses that login.
- If the database fails to start, check `docker compose ps` and `docker compose logs db`. If the page cannot reach FastAPI, try [the direct endpoint](http://127.0.0.1:8000/api/health) to isolate the proxy.

### Phase 0 check record

A clean copy passed dependency installation, both API tests and the production build. With a fresh PostgreSQL volume, the browser showed FastAPI as **Reachable** and PostgreSQL as **Connected**. The health request through Vite returned HTTP 200. Separate simulated checks covered outages and recovery.

The live check used alternate ports because the default ports were occupied. To reproduce it, change the proxy target in `frontend/vite.config.ts` to `http://127.0.0.1:8001`, use `--port 8001` with Uvicorn and start Vite with `npm run dev -- --port 5174`. Open [the alternate local page](http://127.0.0.1:5174/).

## Backlog

| Phase | Task | Acceptance check | Status |
| --- | --- | --- | --- |
| 0 | Local setup and health page | A fresh checkout starts and the page confirms the API and a live PostgreSQL query | Complete |
| 1 | Migrate and import the travel workbook | Two seed runs produce 10 unique destinations with source-linked records and documented route gaps | Pending |
| 2 | Trip form and browsing | A valid request can select Charikot or Chitwan from the catalog | Pending |
| 3 | Semantic and tag recommendations | Both rankers score the same profiles and the page explains recommendations | Pending |
| 4 | Itineraries and party costs | Solo and group plans account for capacity and flag missing charges | Pending |
| 5 | Nearby stops and budget fallback | Charikot offers both revision choices and cheaper options precede alternative destinations | Pending |
| 6 | Testing, security and evaluation | Checks and defense cases pass and measured Precision@3 and nDCG@3 are recorded | Pending |
| 7 | Defense preparation | The documented walkthrough works after a clean restart with prepared data and model | Pending |
