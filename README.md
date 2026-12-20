# TripSathi

[Open TripSathi](https://tripsathi-woad.vercel.app) · [Check service status](https://tripsathi-woad.vercel.app/status)

The free API can take about a minute to start after a period of inactivity.

TripSathi helps travelers explore Nepal and plan trips from Kathmandu. The initial catalog includes ten destinations. Choose a destination directly or enter your interests and an optional English note to get up to three recommendations. Compare AI matches with shared interests, explore local activities and check source-linked prices.

[Register or sign in](#traveler-accounts) by email or with Google. Guest planning remains available. See the [admin panel](#admin-panel) for catalog and user management.

**Phase 6 is complete.** See the [test results and ranking comparison](#phase-6-verification-and-ranking-evaluation). Build a [day-by-day itinerary](#phase-4-itineraries-and-costs), [preview nearby stops and cheaper trips](#phase-5-nearby-stops-and-cheaper-trips), then print or save a PDF. Six of the original destinations support a schedule. The other four explain which travel details are missing. See the [project backlog](#backlog).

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

Open [TripSathi](http://localhost:5173/). On the [system status page](http://localhost:5173/status), confirm that FastAPI shows **Reachable** and PostgreSQL shows **Connected**.

If the default ports are busy, use `--port 8001` in the Uvicorn command and replace `npm run dev` with `TRIPSATHI_API=http://127.0.0.1:8001 npm run dev -- --port 5174`. Open [the planner on port 5174](http://localhost:5174/) or [its status page](http://localhost:5174/status).

To stop the app, press Ctrl+C in both terminals and run `docker compose down` at the repository root. This keeps the database volume. PostgreSQL reads the initial passwords only when it creates the database. Editing `.env` alone won't rotate existing passwords.

## Hosted releases

Merges to `main` deploy the React app from `frontend/` on Vercel and API changes
from `backend/` on Render. The services deploy independently. Keep the frontend
compatible with the live API until the new backend is healthy.

**Before merging a database change**, follow the [migration and release steps](backend/migrations/README.md).
Render checks the Neon revision during the build. A mismatch stops the release
and leaves the previous API running. The build never upgrades or seeds the database.

Vercel runs `npm run build`, proxies `/api/*` to Render and serves the React app at
`/admin` and `/status`. Keep the proxy destination in `frontend/vercel.json` and
Render's `PUBLIC_ORIGIN` in sync with the production URLs. Check the
[public health endpoint](https://tripsathi-woad.vercel.app/api/health) after release.

## Traveler accounts

You can plan as a guest. Signing in leaves your current trip on screen. Choose **Save plan** to keep an itinerary across visits.

1. Open [TripSathi](http://localhost:5173/) and choose **Register**. On a phone, choose **Sign in → Create an account**.
2. Enter your name, email and a password of 8–128 characters with at least one uppercase letter, one lowercase letter, one number and one special character. Spaces do not count as special characters. Confirm the password and select **Create account**. You are signed in immediately.
3. Use the name or initial in the header to check your email or **Sign out**. Choose **Sign in** to return with the same email and password.
4. With Google enabled, choose **Continue with Google** from either form. Your first successful Google sign-in creates an account. If you already registered that email with a password, sign in with your password first. Open your account and choose **Continue with Google** using the same email to connect it.

### Saved trips

1. Generate an itinerary and select **Save plan**. If prompted, sign in or register to finish saving it.
2. Open [Saved trips](https://tripsathi-woad.vercel.app/#saved) from the header bookmark or **Your account → Saved trips**. Select **View trip** to reopen the day-by-day schedule and cost breakdown or print a PDF.
3. Use **Remove** and confirm to delete one saved plan. Deleting an account also removes its saved trips.

Only the owner can open a saved trip. The saved schedule and estimates stay as they were when saved. Check prices before traveling. Saving the same plan twice keeps one copy. A revised plan can be saved separately. The private preference note is excluded.

### Manage your profile

Select your name or initial in the header to open **Your account**.

- **Edit profile** changes your name or TripSathi email. If you change your email, use the new one for email sign-in. Your connected Google account stays the same.
- **Change password** asks for your current password and a new password that meets the registration requirements. Your existing password still works until you change it. If you joined with Google, **Set password** adds email sign-in to your TripSathi account.
- **Delete account** opens a confirmation screen. Choose **Cancel** to keep your account. **Delete my account** permanently removes your TripSathi profile, login methods and all sessions. Your Google account stays active.

Changing the email or password and deleting the account require the current TripSathi password. Google-only users confirm with their connected Google account instead. After an email or password change, the current browser receives a new session and all other sessions end.

### Enable Google sign-in

Create or reuse a [Google Identity Services web client](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid). Set the authorized JavaScript origins to include `http://localhost` and `http://localhost:5173`. Put these settings in the root `.env` and restart FastAPI.

```dotenv
GOOGLE_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
GOOGLE_ORIGIN=http://localhost:5173
```

Use the **web client ID** only. This popup flow needs no Google client secret or redirect endpoint. Leave the ID blank to use email alone. When the client accepts a single frontend origin, `GOOGLE_ORIGIN` lets visitors on other addresses open the correct site. For another port or host, register the exact origin with Google and update the setting. Browser sessions are separate for `127.0.0.1` and `localhost`.

### Upgrade an existing checkout

With PostgreSQL running, install the additional dependencies and apply migrations through `0006` before restarting FastAPI. New checkouts already do this in [Quick start](#quick-start).

```sh
cd backend
uv pip install -r requirements.txt
uv run --env-file ../.env alembic upgrade head
cd ..
```

The app stores Argon2id password hashes and digests of random session tokens in PostgreSQL. Sessions expire after seven days. Signing out revokes the current session. The HTTP-only cookie uses the Secure flag on HTTPS. Account requests use the same origin, and state changes require a custom header. The Google endpoint [verifies the ID token](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token), checks the browser nonce and verified email and identifies returning accounts by Google subject.

Email registration has no inbox verification or password recovery yet. Before a public deployment, use HTTPS, preserve the public host and scheme at the trusted proxy and configure shared rate limiting. The local attempt limit is per process and client address.

## Admin panel

Your role appears in the navigation bar and, after sign-in, in your profile.
Open [the hosted admin panel](https://tripsathi-woad.vercel.app/admin) or
[the local panel](http://localhost:5173/admin) with an Admin account.

| Role | Access |
| --- | --- |
| Guest | Browse destinations, plan a trip and export a PDF. Sign in or register for an account. |
| Traveler | All guest planning tools plus private saved trips, profile settings and sign-in methods. |
| Admin | All traveler tools plus catalog and price editing, user lookup and traveler session revocation. |

Email and Google registration both create travelers. The API determines the
role from the session and database. Guests receive HTTP 401 on admin requests
and travelers receive HTTP 403. Only the offline command can change membership.

### Grant or revoke access locally

1. Register the intended administrator as a regular TripSathi account. Verify who controls the account before granting access. Email registration has no inbox confirmation.
2. With the database running, run the following from the repository root. Replace `admin@example.com` with the registered email.

```sh
cd backend
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python manage_admin.py grant admin@example.com
```

3. Restart FastAPI after upgrading the code and sign in again. Future role changes take effect without a restart.

To remove access, run `uv run --env-file ../.env python manage_admin.py revoke admin@example.com` from `backend`. Granting or revoking a role ends all sessions for that account. A repeated command leaves existing sessions alone. Membership follows the account ID across email changes. Deleting the account removes its membership. A new registration with the same email starts as a traveler.

### Manage the catalog and users

Choose **Destinations → Add destination**. Enter the name, district, planning hub, interests, description, access from Kathmandu, source URL and date checked. TripSathi assigns a permanent ID. Names must be unique across published, draft and archived records.

- **Save draft** keeps the listing private. **Preview & publish** shows the traveler view before you confirm publication. A published place appears in Explore. **Listing only** means itinerary planning still needs supported routes, timing, prices and scheduling rules. The panel does not create those records.
- **Cover photo** accepts a still JPEG, PNG or WebP up to 5 MB and 20 megapixels. Use photos you have permission to publish. TripSathi saves a resized JPEG in PostgreSQL. **Use default photo** restores the original catalog image or the general travel image.
- **Edit** updates a published listing immediately when saved. A hub linked to transport is read-only. Use the status filter or search by name, district, ID or interest. Select the missing quote count to see which rates need attention.
- **Archive** hides the destination from the public catalog, recommendations and new plans after confirmation. It keeps prices, routes, photos and nearby stops. Filter by **Archived** and choose **Restore** to return a place to drafts. Review it and publish again when ready.

#### Other admin tools

- **Prices** lists the existing rates for transport, activities, stays and meals. Filter by destination or search by item or ID. Keep the charge unit and visitor category in mind. Enter both amounts for a range, repeat the amount for a fixed rate or leave the maximum blank for a starting price.
- **Quotes needed** lists records without a rate. Record evidence, the source, date and notes when filling a quote. Choosing **Quote needed** clears both amounts. A missing rate is distinct from a confirmed zero price. A charge can still be incomplete if timing, capacity or the unit is unknown.
- **Users** lists accounts and active session counts. Search by name or email. **Sign out** ends a traveler’s sessions after confirmation. The traveler can sign in again. Role changes remain local to the management command.

Saves update the live database. Reload an open traveler page and generate a fresh plan to see changes. If another edit supersedes yours, close the editor and refresh before retrying. Rerunning the seed preserves edits and archive decisions.

The API checks the session and database membership on every admin request. The application role has read-only access to membership and limited catalog writes under [migration 0004](backend/migrations/versions/0004_admin_panel.py) and [migration 0005](backend/migrations/versions/0005_destination_management.py). It cannot delete destinations. The management command uses the database administrator. No existing account is promoted by migration or registration.

## Try a recommendation

1. From the home page, choose **Plan a trip**. Start in Kathmandu with three days, select **Group**, and enter four travelers and a total budget of NPR 60,000. Select **Nature** and **Wildlife**.
2. Select **Find destinations**. Switch between **AI match** and **Shared interests**. In the seeded catalog, Chitwan should appear first in both lists with a riverfront walk and a jeep safari.
3. Select **Plan this trip** on the Chitwan card, or open its title and select **Choose this destination**. Check the three-day schedule and the group estimate of **NPR 47,336–58,936**. On mobile, open **Breakdown**. Expand **Lodging** and **Activities** to see the room and ticket calculations.
4. Select **Edit trip**. Keep the same inputs and change the budget to NPR 50,000, then select **Build itinerary**. The upper estimate exceeds this budget by NPR 8,936. Repeat with NPR 20,000 to see a minimum shortfall of NPR 27,336.

## Phase 1 catalog

For an existing Phase 0 installation, start the database and run these commands from the repository root.

```sh
cd backend
uv pip install -r requirements.txt
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python seed.py
```

To import the original workbook directly, run `uv run --env-file ../.env python seed.py --workbook "../TripSathi Nepal Travel Data.xlsx"` from `backend`. To compare the original to the snapshot, run `uv run python workbook.py "../TripSathi Nepal Travel Data.xlsx" | diff - data/catalog.json`.

The migration and seed commands use the local database administrator. FastAPI has limited write access to accounts, sessions and the editable fields in the [admin panel](#admin-panel). Seeding validates the complete input before writing, inserts missing IDs in one transaction and leaves existing records untouched. Rerunning the seed will neither apply replacements nor delete old records.

- [All destinations](http://127.0.0.1:8000/api/destinations) lists profiles, interests, access notes and sources.
- [Charikot](http://127.0.0.1:8000/api/destinations/D01) and [Chitwan](http://127.0.0.1:8000/api/destinations/D02) show the detail response with activities, nearby places, transport legs, stays and meals.
- [Catalog notes](docs/catalog.md) explain price units, missing charges and timing gaps for the demo routes.

## Phase 2 trip requests

If upgrading from Phase 1, run `npm ci` in `frontend` and restart both servers. [Apply the current migrations](#upgrade-an-existing-checkout) before starting the API.

- Start in Kathmandu, the only seeded origin. Enter a duration of 1–30 days, 1–20 travelers, a whole-party budget of NPR 1–10,000,000 and at least one interest. The optional note accepts up to 300 characters.
- `POST /api/trip-requests/validate` checks the request and outbound route availability. Without a destination it returns eligible catalog IDs in catalog order. With a destination it also warns if a separate return route is missing. The API omits the note from responses. Refreshing clears the draft.
- Destination pages list individual prices and missing quotes. Building an itinerary checks timing and calculates trip costs for the selected party.
- Photos, fonts and icons are served locally. See [photo credits](frontend/public/credits.html) and [font and icon licenses](frontend/public/licenses.txt).

### Browser checks

1. Follow the [recommendation demo](#try-a-recommendation). You can also find Chitwan by searching for Sauraha under **All destinations**.
2. Start over and open Charikot directly from the home page. Select **Choose this destination**, then choose one day, **Solo**, NPR 9,000 and **Hiking**. Select **Build itinerary**. The round trip needs more time. Edit the trip to two days for a solo estimate of NPR 5,138–7,138. With three days, the temple visit needs a quote.
3. Try a zero budget and a request without interests. Both should prevent submission. Open [an unavailable destination](http://localhost:5173/#destinations/D99) and check that you can return to the catalog.

Both flows passed in Chromium against the seeded database. Additional checks covered keyboard navigation, layouts from 320 to 1440 pixels, all ten detail pages, a missing return route, empty results and recovery from a simulated catalog outage.

## Phase 3 recommendations

To upgrade an existing checkout, run `uv pip install -r requirements.txt` and `uv run python minilm.py` from `backend`, then restart FastAPI. No database migration is needed. The API never downloads weights during a request. Without verified files, it shows the shared-interest results with an offline notice.

Try an English note about boating and ziplining with **Nature** and **Adventure** to compare the two ranking methods. Choosing a result uses the same planner as choosing directly.

- `POST /api/recommendations` accepts a trip without a selected destination. Both methods score the same destinations with outbound routes from Kathmandu. The response includes an `estimates` map keyed by destination ID. The browser hides unavailable schedules from both lists and shows the budget status for each pick. All destinations remain browsable.
- [Sentence-BERT MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) runs locally on CPU with ONNX Runtime. The tokenizer truncates at 256 tokens. The model averages unpadded token embeddings and normalizes the resulting 384-dimensional vectors for cosine similarity.
- Each server process precomputes catalog vectors at startup using the name, description, tags and distinct activity names. A change to the input text triggers a fresh embedding on the next request. The model revision has its own local directory and each model instance has its own cache. The service encodes the selected interests and optional English note per request without storing the note or its vector.
- The baseline counts shared destination tags. Both methods break ties by destination ID. The API returns both full rankings. The browser shows up to three picks, hiding zero-overlap baseline entries. The cards show catalog evidence for the trip, without assigning individual words a model score.

### Reference cases

[Six synthetic traveler profiles](backend/data/reference_profiles.json) include a hand-assigned grade for every destination. A grade of 2 means a strong fit for the stated experience, 1 a partial fit and 0 little or no support in the catalog. These grades describe interest fit only. See the [Phase 6 comparison](#phase-6-verification-and-ranking-evaluation) for how the planner uses these grades.

The live model and PostgreSQL check scored all ten destinations for each profile. With the seeded catalog, both methods ranked Chitwan first for the wildlife group. For the lakeside profile, AI ranked Pokhara first while the tag tie put Chitwan first. Chromium checks covered switching methods, editing the trip, choosing a recommendation, the offline notice and mobile layouts.

## Phase 4 itineraries and costs

An existing Phase 3 checkout only needs a restart. No new packages, migrations or seed changes are required. Both entry points send a trip to `POST /api/itineraries`. The server validates each edit and rebuilds the schedule and charges from the catalog. A minimal example uses the default bus service.

```sh
curl --fail --show-error http://localhost:5173/api/itineraries \
  -H 'Content-Type: application/json' \
  -d '{"origin":"Kathmandu","destination_id":"D02","days":3,"party_size":4,"budget_npr":60000,"interests":["nature","wildlife"]}'
```

The response contains `plan.days`, `plan.charges` and `plan.summary`. Each step shows when to set off in Nepal time. A visit can include `leave_at` for the walk there and `back_at` for the walk back. Its `start` and `end` refer to time at the site. Timed tours show the departure time, while flexible visits show how long to spend there.

The daily amounts and the category breakdown are two views of the same costs. **Print or save PDF** uses the browser's print dialog. Refreshing clears an unsaved plan. Use **Save plan** before leaving the page.

| Kathmandu round trip | What the seeded catalog supports |
| --- | --- |
| Charikot | Two days for bus travel, a bazaar walk and an overnight stay. A third day adds Dolakha Bhimsen Temple with a 90-minute walk each way and an unconfirmed admission or donation. |
| Chitwan via Sauraha | Two days use the earlier outbound bus and the afternoon jeep safari. Three days allow a riverfront walk and a morning safari or cultural visit. The half-day safari takes up to seven travelers. The canoe and safari tour takes up to eight and reserves the day through sunset. A party beyond the selected tour's limit needs a confirmed group departure. |
| Bhaktapur | Walk from Nyatapola Temple in Taumadhi Square to Dattatreya Square, then stop for lunch. The schedule allows 15 minutes between sights and 90 minutes by road each way. Lunch uses an existing meal allowance. Only overnight trips include a hotel stop. Confirm the rides and prices in advance. |
| Pokhara, Janakpur and Lumbini | Allow at least two days for Pokhara or Janakpur and three for Lumbini. The plans identify missing stay, meal or activity prices. |
| Bandipur, Nagarkot, Ghandruk and Langtang Valley | Incomplete connections, return times or trek stages prevent a usable schedule. Open a destination directly for the specific gap. |

Times are local to Nepal. The planner uses the longer listed travel duration, checks timed departures and reserves time for walks and check-in or checkout. Where departure times are missing it assumes 07:00, or 06:00 for the six-hour private car allowance to Sauraha. Central stays allow 30 minutes at arrival and departure. Most local walks allow 15 minutes each way. Extra days are free time with meals and overnight costs where applicable. Confirm dates, opening hours, walking distances, prices and inclusions before traveling.

### Reading the budget

For the [four-person Chitwan demo](#try-a-recommendation), the two buses cost NPR 8,028. Four safari tickets start at NPR 23,708 including park entry and guide. Two rooms for two nights cost an estimated NPR 7,200–10,400. Seven meals per traveler add NPR 8,400–16,800. That leaves **NPR 1,064** at the upper estimate. See the [catalog notes](docs/catalog.md) for rate sources and limitations.

- Charikot and Sauraha assume two people per room, rounded up to whole rooms. Meal allowances cover one meal on a day trip, two on each overnight trip's arrival and departure days and three on intervening days.
- **Use private car outbound** sets `outbound` to `private_car` for Chitwan. Five people require two four-seat cars. The return still uses the separately priced bus.
- In Bhaktapur and Lumbini, open **Breakdown** on mobile to choose an entry fee. Select a rate only if the whole party qualifies. The API accepts an `entry_id` from `plan.entry_options`. Mixed or unconfirmed groups need a quote.
- **Within budget** requires every charge and an upper estimate within the limit. **May exceed budget** means the range crosses the limit. **Over budget** shows the minimum shortfall. **Incomplete estimate** excludes unknown charges from the subtotal and never counts them as free. A scheduling failure returns `unavailable` with a reason and no days.

## Phase 5 nearby stops and cheaper trips

Restart both servers after updating an existing Phase 4 checkout. The database, catalog and dependencies are unchanged.

### Try a nearby stop

1. Choose **Charikot** from the home page. Start in Kathmandu with **3 days**, **4 travelers**, **Hiking** and **NPR 50,000**. Build the itinerary. Day 2 includes Dolakha Bhimsen Temple.
2. Open **Nearby stops** and select **Kalinchowk Bhagwati Temple**. For the demo, assume all four people qualify for **Regular** return cable car tickets. Leave the ticket category unconfirmed for a mixed group.
3. Compare the two previews. **Replace an activity** uses day 2 and keeps the day 3 return. **Add a day** keeps the original temple visit, adds Kalinchowk on day 3 and moves the return to day 4.
4. **Cancel** keeps the original plan. **Confirm update** rebuilds it with the selected visit. In **Added stops**, check the trip length and estimated total without a visit, then choose **Remove** beside that stop. The planner keeps the other stops, drops unneeded extra days and restores any visit that was replaced. Use **Save plan** to keep the revised itinerary. With a four-day starting plan, day 3 is already free and the planner offers **Use free time**.

| Example for four travelers | Change in known costs | Known group costs |
| --- | ---: | ---: |
| Original three days | — | NPR 24,152–35,752 |
| Replace the day 2 visit | +NPR 2,400 | NPR 26,552–38,152 |
| Add a fourth day, two room nights and twelve meals | +NPR 9,600–14,800 | NPR 33,752–50,552 |

These are incomplete estimates. The [catalog](docs/catalog.md) has no confirmed return 4WD price or capacity for Charikot to Kuri Bazaar. Check temple access charges too. Each road leg allows two hours. The demo reserves 30 minutes for queues, one hour at the temple and one hour in Kuri including lunch. The [cable car operator](https://kalinchowkdarshan.com.np/tickets) lists six minutes per ride, a 4 PM close and a regular NPR 600 return ticket. The plan uses one return ticket per eligible traveler.

Charikot supports the Kuri trip, Kalinchowk and Dolakha Bhimsen. Chitwan supports the Tharu museum, Rapti riverfront and the full-day Gharial Centre safari. The latter includes a packed lunch, so the meal count drops by one per traveler. The planner identifies already included stops and explains missing routes or times. It cannot schedule the Kalinchowk hiking descent from the current data.

### Try a lower budget

The first option keeps the destination, group, trip length and activities. It checks the earlier outbound and return buses for Chitwan. A cheaper plan must lower both ends of the range without introducing missing charges. If its upper estimate still exceeds the budget, TripSathi shows the shortfall or possible overrun and checks other destinations for the same party and duration. Alternatives must have a complete estimate within the budget. A different destination starts a new itinerary.

| Four travelers from Kathmandu with Wildlife | Expected behavior |
| --- | --- |
| Chitwan, 3 days, NPR 60,000, select **Use private car outbound** | The car plan costs NPR 62,063–73,663. **Apply cheaper plan** switches to the 6:30 AM outbound bus and the 4:45 AM return for NPR 44,936–56,536. No alternative destination is needed. |
| Chitwan, 2 days, NPR 30,000, default buses | The earlier return saves NPR 776. The revised range is NPR 37,736–44,136, at least NPR 7,736 over budget. Charikot fits at NPR 16,952–23,352, with different activities. |
| Same two-day trip, NPR 10,000 | The cheaper bus option appears first. No other fully priced trip fits. |

### API changes

`POST /api/itineraries` returns `plan.nearby` with available choices, changed schedules, costs and outstanding quotes. To confirm, append a choice's `edit` to `stops` and use its `days` as the new total trip length. For the four-day example, send `"stops":[{"place_id":"N02","action":"extend","ticket_id":"A01"}]` and `"days":4` with the other trip fields. The server checks the linked products and replays each change. Changing the trip length manually in the form resets nearby stops.

`plan.budget_help` contains the cheaper option and any eligible alternatives. Use `"early_buses":true` with the default outbound mode to accept the Chitwan offer. The server rejects invalid combinations and client-provided costs.

The Phase 5 browser checks covered both Charikot options, a free day, cancel, undo, a failed update and retry, the Chitwan bus change, affordable alternatives and a budget with no match. Chromium checks used widths from 320 to 1440 pixels. The four-day PDF included both temples and the unpriced 4WD. The automated checks below also replay the previews against PostgreSQL and compare the confirmed schedule and costs.

## Phase 6 verification and ranking evaluation

MiniLM ranked relevant destinations higher on average across the [six reference cases](#reference-cases). The biggest constraint was route coverage. For the mountain villages request, MiniLM put Ghandruk, Langtang Valley and Bandipur first. None had enough data for a schedule, so both methods scored zero in the planner. Tag matching had the higher full-catalog nDCG for the shrine hike and old town cases. See the [picks and scores for every profile](docs/ranking-results.md).

| Results averaged over six profiles | MiniLM Precision@3 | MiniLM nDCG@3 | Tag Precision@3 | Tag nDCG@3 |
| --- | ---: | ---: | ---: | ---: |
| Cards shown to travelers | 0.4444 | 0.8333 | 0.3889 | 0.7197 |
| All ten destinations | 0.7778 | 0.9604 | 0.5556 | 0.8160 |

[The evaluation](backend/evaluate.py) sends each saved trip through FastAPI with the seeded PostgreSQL catalog and the pinned MiniLM model on CPU. Both methods use the same 60 grades and break ties by destination ID. MiniLM uses the selected interests and English note. Tag matching uses only the selected interests.

- **Planner cards** exclude unavailable schedules for both methods. Trips with incomplete prices or budget warnings stay visible. Tag matching leaves slots empty if it runs out of destinations with a shared tag. **Full catalog** compares both rankings before these display rules.
- **Precision@3** counts strong and partial matches in the first three places and divides by three. An empty place earns zero.
- **nDCG@3** gives more credit for strong matches near the top. Sum `(2^grade − 1) / log2(rank + 1)` for ranks 1–3 and divide by the best possible sum among the same eligible destinations. If that sum is zero, score the case zero and keep it in the mean.
- These small, synthetic cases check repeatability. They cannot establish what independent travelers would prefer.

### Checks completed locally

- A fresh dependency install passed 87 unit tests, 8 integration tests, Ruff and the TypeScript/Vite production build. The integration tests used the local seeded database and verified model files.
- Chromium matched all 12 planner lists. The [Chitwan example](#reading-the-budget) showed four safari tickets and two shared rooms for two nights. Five travelers required two cars. Both [Kalinchowk revisions and budget fallbacks](#phase-5-nearby-stops-and-cheaper-trips) passed, including retry, undo, no affordable alternative and the missing 4WD quote in the PDF. Layout checks covered 320–1440 pixels.
- The API rejected malformed JSON, invalid bounds and IDs, unsupported dates and client-supplied times and totals. It recalculated plans from the catalog. SQLAlchemy binds parameters. At Phase 6 the catalog grants were read-only. [Migration 0004](#admin-panel) later added column-level update privileges for the panel. Schema creation remains disabled.
- Chromium rendered descriptions and notes as plain text and suppressed a source link containing credentials. Import and display checks restrict source links to HTTP(S). Cross-origin requests received no access grants. The submitted notes stayed out of API responses and routine test logs. Neither local database password appeared in tracked files, frontend assets or test logs.
- The Python audit flagged [pytest's temporary directory handling](https://github.com/advisories/GHSA-6w46-j5rx-g56g). After upgrading pytest from 8.4.2 to 9.0.3, both `pip-audit` and `npm audit` reported no known vulnerabilities. These checks cover the local demo. Other browsers and a hosted HTTPS deployment remain untested.

To reproduce the comparison and dependency checks, complete the [setup](#quick-start) and run from the repository root. An empty diff means the report matches.

```sh
cd backend
uv pip install -r requirements.txt
uv run --env-file ../.env python evaluate.py | diff -u ../docs/ranking-results.md -
uv pip check
packages=$(mktemp)
uv pip freeze > "$packages"
uvx pip-audit -r "$packages" --no-deps --disable-pip
rm "$packages"
cd ../frontend
npm audit
cd ..
```

## Verification

Run the tests and production build from the repository root after installing dependencies. The catalog tests and ranking comparison expect the original ten published destinations and their reference prices. If your working catalog has changed, use a separate database in the local Compose instance. Run the following once with a new database name, keeping the exported variable in the test shell for subsequent commands.

```sh
export TRIPSATHI_DB_NAME=tripsathi_test
docker compose exec -T db createdb -U postgres "$TRIPSATHI_DB_NAME"
cd backend
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python seed.py
cd ..
```

Run the checks in that shell. Use `unset TRIPSATHI_DB_NAME` afterwards to return to the default database.

```sh
cd backend
uv run --env-file ../.env python -m pytest -q
uv run --env-file ../.env python -m pytest -q integration_catalog.py integration_accounts.py integration_admin.py
# Requires the local MiniLM files and seeded PostgreSQL
uv run --env-file ../.env python -m pytest -qs integration_recommendations.py

cd ../frontend
npm run build
cd ..
```

The admin tests check guest and traveler denials, role changes, draft and cover privacy, publication, archive and restore, catalog validation, concurrent edits and forced sign-out. Test writes roll back. PostgreSQL can leave gaps in generated IDs.

The account integration tests roll back their PostgreSQL changes. They exercise registration, returning users, linking, session expiry, profile edits, password changes, account deletion and logout. They also verify that another user’s account and sessions stay intact. A temporary signing key stands in for Google’s public-key service so the verifier runs without a personal Google account.

The health tests use in-memory SQLite and simulate a connection failure. Catalog integration tests require the local migrated and seeded database. They exercise repeat imports in a temporary schema and read the live catalog through FastAPI. The planner tests cover capacity, budget boundaries, missing charges, conflicting starts, client-supplied totals and daily cost reconciliation. The live model check compares recommendation estimates with direct itinerary requests for all 60 profile and destination pairs.

### Check the running services

With all three services running, request the health endpoint through Vite. Use port 5174 if you chose the alternate ports.

```sh
curl --fail --show-error http://localhost:5173/api/health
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
| 4 | Itineraries and party costs | Solo and group plans account for capacity and flag missing charges | Complete |
| 5 | Nearby stops and budget fallback | Charikot offers both revision choices and cheaper options precede alternative destinations | Complete |
| 6 | Testing, security and evaluation | Checks and defense cases pass and measured Precision@3 and nDCG@3 are recorded | Complete |
| Accounts | Email and Google sign-in and profile settings | A traveler can register, sign in, edit their profile, change their password, sign out and delete their account | Complete |
| Admin | Manage destination listings, rates and traveler sessions | Administrators can create, preview, publish, edit, archive and restore destinations, resolve missing prices and sign out travelers | Complete |
| 7 | Defense preparation | The documented walkthrough works after a clean restart with prepared data and model | Pending |
