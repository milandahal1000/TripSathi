# Releasing the API on Render

## Changes to an existing database

1. From the reviewed commit, test the upgrade against an isolated Neon branch.
   Confirm the running API can still use the upgraded schema. For a breaking
   change, add the new schema first and remove the old one in a later release.
2. Before merging, confirm the target database and recovery point. From
   `backend/` in a private shell, set `MIGRATION_DATABASE_URL` to the direct
   owner URL for that database. Keep it out of Render and source control.
   Run the following commands with the project dependencies installed.

   ```sh
   alembic current
   alembic heads
   alembic upgrade head
   alembic current --check-heads
   unset MIGRATION_DATABASE_URL
   ```

3. Merge after the check passes. Verify the new commit is live on Render and
   the [proxied health check](https://tripsathi-woad.vercel.app/api/health)
   returns `{"api":"ok","database":"ok"}`. If the build blocks a release, check
   the target, grants and revision before retrying the latest commit. Avoid
   stamping or downgrading production to force a match.

## First deployment only

Use a separate database and a login role named `tripsathi` without elevated
privileges. Apply the migrations as above. As owner, run
`GRANT SELECT ON public.alembic_version TO tripsathi` once so the app can
read the revision. With the direct owner URL set, run `python seed.py` once
to load the checked-in catalog without copying local accounts. Local Docker
still uses the two password settings when both URLs are absent.

## Render settings

Use Python 3.12, root `backend`, branch `main`, auto-deploy **On Commit** and
health path `/api/health`. Set `PUBLIC_ORIGIN` to the exact HTTPS frontend
origin and `DATABASE_URL` to the limited role's pooled URL. The build passes
that same URL only to Alembic's read-only revision check.

```sh
pip install -r requirements.txt && MIGRATION_DATABASE_URL="${DATABASE_URL:?}" alembic current --check-heads && python minilm.py
```

Start with `uvicorn main:app --host 0.0.0.0 --port "$PORT"`.
