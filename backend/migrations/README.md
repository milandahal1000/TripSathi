# Releasing TripSathi on Railway

## Changes to an existing database

1. Test the upgrade against an isolated PostgreSQL database.
   Confirm the running API can still use the upgraded schema. For a breaking
   change, add the new schema first and remove the old one in a later release.
2. Before pushing or merging to `main`, confirm the target database and recovery point. From
   `backend/` in a private shell, set `MIGRATION_DATABASE_URL` to the direct
   owner URL for that database. Keep it out of the web service and source control.
   Run the following commands with the project dependencies installed.

   ```sh
   alembic current
   alembic heads
   alembic upgrade head
   alembic current --check-heads
   unset MIGRATION_DATABASE_URL
   ```

   For simulated estimates and trekking routes, apply `0007` and run
   `python seed.py` after the revision check and before unsetting
   `MIGRATION_DATABASE_URL`. This inserts missing transfers, rates, permit
   options and 20 fallback estimates. Existing prices and edits are preserved.
   Release the updated frontend with the API so the estimates carry labels.

3. Merge to `main` after the check passes to [trigger the Railway deployment](../../README.md#hosted-releases).
   Verify the [health check](https://tripsathi-production.up.railway.app/api/health)
   returns `{"api":"ok","database":"ok"}`. If the check fails, verify
   the target, grants and revision before retrying the latest commit. Avoid
   stamping or downgrading production to force a match.

## First deployment only

Use a separate database and a login role named `tripsathi` without elevated
privileges. Apply the migrations as above. As owner, run
`GRANT SELECT ON public.alembic_version TO tripsathi` once so the app can
read the revision. With the direct owner URL set, run `python seed.py` once
to load the checked-in catalog without copying local accounts. Local Docker
still uses the two password settings when both URLs are absent.

## Railway settings

Deploy from the repository root. Set the web service's `DATABASE_URL` to
the private PostgreSQL URL for the limited `tripsathi` login. The database
service's default URL uses the owner role. Set `PUBLIC_ORIGIN` to the exact
HTTPS origin and point the generated domain at the web service's `PORT`
(8080 by default). Use `/api/health` to check connectivity.
