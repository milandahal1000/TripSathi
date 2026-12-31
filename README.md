# TripSathi

[Open TripSathi](https://tripsathi-production.up.railway.app) · [About us](https://tripsathi-production.up.railway.app/about) · [Contact us](https://tripsathi-production.up.railway.app/contact) · [Check service status](https://tripsathi-production.up.railway.app/status)

The Railway service can take a moment to wake up after a period of inactivity.

The [Android app and build guide](mobile/README.md) cover installing the testing APK, using the same traveler account on web and phone, and downloading saved itineraries for offline use.

The footer links to the planner, saved trips, About us and Contact us.
Contact us opens a draft in the traveler's email app for review and sending.
Travelers who use webmail can copy the address and message instead.
TripSathi does not collect or store contact messages.

TripSathi helps travelers explore Nepal and plan trips from Kathmandu. Choose a destination directly or enter your interests and an optional English note to get up to three recommendations. **Best Match** considers your itinerary and budget. Compare it with **AI Match** and **Shared Interests**, explore local activities and check source-linked prices.

[Register or sign in](#traveler-accounts) by email. Google sign-in is optional and requires a configured client ID. Guest planning remains available. See the [admin panel](#admin-panel) for catalog and user management.

All ten original destinations support a schedule for suitable trip lengths. Build a [day-by-day itinerary](#phase-4-itineraries-and-costs), [preview nearby stops and cheaper trips](#phase-5-nearby-stops-and-cheaper-trips), then print or save a PDF. Four destinations use [labeled simulated estimates](#simulated-estimates) where prices or capacities are missing. See the [ranking comparison](docs/simulation-results.md) and [project backlog](#backlog).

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

The model setup downloads about 91 MB from Hugging Face and verifies both files. Later runs reuse the local copy. Without the model, Best Match and Shared Interests remain available, and the planner ignores the optional note. The checked-in catalog works without the original spreadsheet.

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

The [TripSathi project on Railway](https://railway.com/project/b3bda941-1e27-4d43-aef5-78347385c600)
has a web service named `tripsathi` and a private `Postgres` service. The root
Dockerfile builds the React app, downloads and verifies MiniLM and runs
`backend/production.py` with Uvicorn. The planner, admin panel, status page
and API share one HTTPS origin.

Railway automatically deploys the web service on pushes and merges to
[`main`](https://github.com/milandahal1000/TripSathi/tree/main). Other branches
leave production unchanged. Run the tests and complete any required
[database migrations](backend/migrations/README.md) before merging. The build
does not migrate or seed PostgreSQL.

In Railway, open **tripsathi → Deployments** and match the GitHub commit
to the release. Railway checks `/api/health` before switching traffic to the
new version.

Check [API and database health](https://tripsathi-production.up.railway.app/api/health)
and [browse destinations](https://tripsathi-production.up.railway.app/#destinations)
after release.

## Traveler accounts

You can plan as a guest. Signing in leaves your current trip on screen. Choose **Save plan** to keep an itinerary across visits.

1. Open [TripSathi](http://localhost:5173/) and choose **Register**. On a phone, choose **Sign in → Create an account**.
2. Enter your name, email and a password of 8–128 characters with at least one uppercase letter, one lowercase letter, one number and one special character. Spaces do not count as special characters. Confirm the password and select **Create account**. You are signed in immediately.
3. Use the name or initial in the header to check your email or **Sign out**. Choose **Sign in** to return with the same email and password.
4. Choose **Sign in with Google** or **Sign up with Google**. Your first successful Google sign-in creates an account. If you already registered that email with a password, sign in with your password first. Open your account and choose **Continue with Google** using the same email to connect it.

### Saved trips

1. Generate an itinerary and select **Save plan**. If prompted, sign in or register to finish saving it.
2. Open [Saved trips](https://tripsathi-production.up.railway.app/#saved) from the header bookmark or **Your account → Saved trips**. Select **View trip** to reopen the day-by-day schedule and cost breakdown or print a PDF.
3. Use **Remove** and confirm to delete one saved plan. Deleting an account also removes its saved trips.

Only the owner can open a saved trip. The saved schedule and estimates stay as they were when saved. Check prices before traveling. Saving the same plan twice keeps one copy. A revised plan can be saved separately. The private preference note is excluded.

### Manage your profile

Select your name or initial in the header to open **Your account**.

- **Edit profile** changes your name or TripSathi email. If you change your email, use the new one for email sign-in. Your connected Google account stays the same.
- **Change password** asks for your current password and a new password that meets the registration requirements. Your existing password still works until you change it. If you joined with Google, **Set password** adds email sign-in to your TripSathi account.
- **Delete account** opens a confirmation screen. Choose **Cancel** to keep your account. **Delete my account** permanently removes your TripSathi profile, login methods and all sessions. Your Google account stays active.

Changing the email or password and deleting the account require the current TripSathi password. Google-only users confirm with their connected Google account instead. After an email or password change, the current browser receives a new session and all other sessions end.

### Enable Google sign-in

In [Google Auth Platform](https://console.cloud.google.com/auth/clients), create or select a client of type **Web application**. Follow [Google’s setup guide](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid) for branding and audience settings.

For Railway, add `https://tripsathi-production.up.railway.app` to **Authorized JavaScript origins**. Set `GOOGLE_CLIENT_ID` on the **tripsathi** web service to the public client ID ending in `.apps.googleusercontent.com` and deploy the change. Check that `/api/auth/session` reports `google_enabled: true`, then open [Sign in](https://tripsathi-production.up.railway.app/?signin) and choose a Google account.

For local development, authorize `http://localhost` and `http://localhost:5173`. Put these settings in the root `.env` and restart FastAPI.

```dotenv
GOOGLE_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
GOOGLE_ORIGIN=http://localhost:5173
```

Use the **web client ID** only. This popup flow needs no Google client secret or redirect endpoint. With the ID blank, the button is marked unavailable and email sign-in remains available. When the client accepts a single frontend origin, `GOOGLE_ORIGIN` lets visitors on other addresses open the correct site. For another port or host, register the exact origin with Google and update the setting. Browser sessions are separate for `127.0.0.1` and `localhost`.

### Upgrade an existing checkout

With PostgreSQL running, install the dependencies, apply migrations through `0007` and rerun the seed before restarting FastAPI. This adds [route and price records](docs/catalog.md#supplemental-private-transfers) and a separate table of simulated estimates. Existing records and saved plans are preserved. New checkouts already do this in [Quick start](#quick-start).

```sh
cd backend
uv pip install -r requirements.txt
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python seed.py
cd ..
```

The app stores Argon2id password hashes and digests of random session tokens in PostgreSQL. Sessions expire after seven days. Signing out revokes the current session. The HTTP-only cookie uses the Secure flag on HTTPS. Account requests use the same origin, and state changes require a custom header. The Google endpoint [verifies the ID token](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token), checks the browser nonce and verified email and identifies returning accounts by Google subject.

Email registration has no inbox verification or password recovery yet. Before a public deployment, use HTTPS, preserve the public host and scheme at the trusted proxy and configure shared rate limiting. The local attempt limit is per process and client address.

## Admin panel

Your role appears in the navigation bar and, after sign-in, in your profile.
Open [the hosted admin panel](https://tripsathi-production.up.railway.app/admin) or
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
- **Simulated estimates** lists the 20 fallback ranges. Edit the assumed range or occupancy independently of the catalog price. Enter both sourced amounts and any confirmed capacity to retire the simulation for a line. A fixed zero is valid. Reopening a quote restores the simulation. Saving updates new searches and leaves existing saved itineraries unchanged.
- **Users** lists accounts and active session counts. Search by name or email. **Sign out** ends a traveler’s sessions after confirmation. The traveler can sign in again. Role changes remain local to the management command.

Saves update the live database. Reload an open traveler page and generate a fresh plan to see changes. If another edit supersedes yours, close the editor and refresh before retrying. Rerunning the seed preserves edits and archive decisions.

The API checks the session and database membership on every admin request. The application role has read-only access to membership and limited catalog writes under [migration 0004](backend/migrations/versions/0004_admin_panel.py), [migration 0005](backend/migrations/versions/0005_destination_management.py) and [migration 0007](backend/migrations/versions/0007_simulated_rates.py). It cannot delete destinations. The management command uses the database administrator. No existing account is promoted by migration or registration.

## Try a recommendation

1. From the home page, choose **Plan a trip**. Start in Kathmandu with three days, select **Group**, and enter four travelers and a total budget of NPR 60,000. Select **Nature** and **Wildlife**.
2. Select **Find destinations**. Best Match should show Chitwan first with a riverfront walk, a jeep safari and NPR 1,064 remaining at the upper estimate. Switch to **AI Match** and **Shared Interests** to compare the other rankings.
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
- `POST /api/trip-requests/validate` checks the request and outbound route availability. Without a destination it returns eligible catalog IDs in catalog order. With a destination it also warns if a separate return route is missing. The API omits the note from responses. Refreshing clears unsubmitted edits and the optional note.
- Destination pages list individual prices and missing quotes. Building an itinerary checks timing and calculates trip costs for the selected party.
- Photos, fonts and icons are served locally. See [photo credits](frontend/public/credits.html) and [font and icon licenses](frontend/public/licenses.txt).

### Browser checks

1. Follow the [recommendation demo](#try-a-recommendation). You can also find Chitwan by searching for Sauraha under **All destinations**.
2. Start over and open Charikot directly from the home page. Select **Choose this destination**, then choose one day, **Solo**, NPR 9,000 and **Hiking**. Select **Build itinerary**. The round trip needs more time. Edit the trip to two days for a solo estimate of NPR 5,138–7,138. With three days, the temple visit needs a quote.
3. Try a zero budget and a request without interests. Both should prevent submission. Open [an unavailable destination](http://localhost:5173/#destinations/D99) and check that you can return to the catalog.

Both flows passed in Chromium against the seeded database. Additional checks covered keyboard navigation, layouts from 320 to 1440 pixels, all ten detail pages, a missing return route, empty results and recovery from a simulated catalog outage.

## Phase 3 recommendations

Follow the [upgrade instructions](#upgrade-an-existing-checkout) and run `uv run python minilm.py` from `backend` to enable AI Match. Restart FastAPI. The API never downloads weights during a request.

Try an English note about boating and ziplining with **Nature** and **Adventure** to compare the three ranking methods. Choosing a result uses the same planner as choosing directly.

- `POST /api/recommendations` accepts a trip without a selected destination. The server builds one default plan per eligible destination and returns its summary in `estimates`, keyed by ID. Only trips with a schedule appear on cards. All published destinations remain browsable.
- When the schedule requires more days, the estimate includes `minimum_days`. The website explains timing conflicts for a destination named in the note or, if there are no direct matches, up to two places that match the selected interests. The suggested duration button reruns the search with the same group, budget, interests and note. Best Match labels picks with no shared destination or activity interests as alternatives.
- The default `rankings.hybrid` list includes schedulable destinations, ordered by descending `score` and then destination ID. Each row includes the six `components`, matched tags, matching scheduled visits, days with plans, budget status and categories needing prices. The UI reads monetary amounts from the same `estimates` map. Older APIs without this list still work.
- [Sentence-BERT MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) runs locally on CPU with ONNX Runtime. The tokenizer truncates at 256 tokens. The model averages unpadded token embeddings and normalizes the resulting 384-dimensional vectors for cosine similarity.
- Each server process precomputes catalog vectors at startup using the name, description, tags and distinct activity names. A change to the input text triggers a fresh embedding on the next request. The model revision has its own local directory and each model instance has its own cache. The service encodes the selected interests and optional English note per request without storing the note or its vector.
- The baseline counts shared destination tags. AI Match and Shared Interests return their full rankings before schedule filtering. All three methods break ties by destination ID. The browser shows up to three picks, hiding zero-overlap baseline entries.

### Reference cases

[Six synthetic traveler profiles](backend/data/reference_profiles.json) include a hand-assigned grade for every destination. A grade of 2 means a strong fit for the stated experience, 1 a partial fit and 0 little or no support in the catalog. These grades describe interest fit only. See the [Phase 6 comparison](#phase-6-verification-and-ranking-evaluation) for how the planner uses these grades.

All three methods rank Chitwan first for the wildlife group. For the lakeside profile, AI Match ranks Pokhara first while Best Match and Shared Interests put Chitwan first. See the [Best Match evaluation](#best-match-evaluation) for the expanded results.

## Phase 4 itineraries and costs

Both entry points send a trip to `POST /api/itineraries`. The server validates each edit and rebuilds the schedule and charges from the catalog. A minimal example uses the default bus service.

```sh
curl --fail --show-error http://localhost:5173/api/itineraries \
  -H 'Content-Type: application/json' \
  -d '{"origin":"Kathmandu","destination_id":"D02","days":3,"party_size":4,"budget_npr":60000,"interests":["nature","wildlife"]}'
```

The response contains `plan.days`, `plan.charges` and `plan.summary`. Each step shows when to set off in Nepal time. A visit can include `leave_at` for the walk there and `back_at` for the walk back. Its `start` and `end` refer to time at the site. Timed tours show the departure time, while flexible visits show how long to spend there.

The daily amounts and the category breakdown are two views of the same costs. **Print or save PDF** uses the browser's print dialog.

Back returns to the last built itinerary while edits stay in the form. When session storage is available, the tab keeps the latest itinerary request, including the group, budget, interests, transport and stops. It excludes the free-text note and account details. Reloading the itinerary or nearby stops requires a connection and rebuilds the plan using current prices. **Start over** and signing out clear the stored request in that tab. Use **Save plan** to keep a dated copy across devices.

| Kathmandu round trip | What the seeded catalog supports |
| --- | --- |
| Charikot | Two days for bus travel, a bazaar walk and an overnight stay. A third day adds Dolakha Bhimsen Temple with a 90-minute walk each way and an unconfirmed admission or donation. |
| Chitwan via Sauraha | Two days use the earlier outbound bus and the afternoon jeep safari. Three days allow a riverfront walk and a morning safari or cultural visit. The half-day safari takes up to seven travelers. The canoe and safari tour takes up to eight and reserves the day through sunset. A party beyond the selected tour's limit needs a confirmed group departure. |
| Bhaktapur | Walk from Nyatapola Temple in Taumadhi Square to Dattatreya Square, then stop for lunch. The schedule allows 15 minutes between sights and 90 minutes by road each way. Lunch uses an existing meal allowance. Only overnight trips include a hotel stop. Confirm the rides and prices in advance. |
| Pokhara, Janakpur and Lumbini | Allow at least two days for Pokhara or Janakpur and three for Lumbini. The plans identify missing stay, meal or activity prices. |
| Bandipur | At least two days. A direct private transfer and a 60-minute walk through the bazaar and Tundikhel, with a separate return journey. |
| Nagarkot | A 45-minute daytime viewpoint visit. A day trip includes lunch before the return drive. Both new routes require [price confirmations](docs/catalog.md#supplemental-private-transfers). |
| Ghandruk | Four days minimum. Take the Kathmandu bus to Pokhara, transfer to Kimche, walk up to Ghandruk and return via Kimche and Pokhara. |
| Langtang Valley | Eleven days minimum. Travel via Syabrubesi and Lama Hotel, stop at Ghodatabela and Langtang village, reach Kyanjin Gompa, then return by trail and road. Includes two acclimatization days and a Kathmandu buffer. See the [trekking assumptions](docs/catalog.md#trekking-routes). |

Times are local to Nepal. The planner uses the longer listed travel duration, checks timed departures and reserves time for walks and check-in or checkout. Where departure times are missing it assumes 07:00, or 06:00 for the six-hour private car allowance to Sauraha. Central stays allow 30 minutes at arrival and departure. Most local walks allow 15 minutes each way. Extra days are free time with meals and overnight costs where applicable. Confirm dates, opening hours, walking distances, prices and inclusions before traveling.

### Reading the budget

For the [four-person Chitwan demo](#try-a-recommendation), the two buses cost NPR 8,028. Four safari tickets start at NPR 23,708 including park entry and guide. Two rooms for two nights cost an estimated NPR 7,200–10,400. Seven meals per traveler add NPR 8,400–16,800. That leaves **NPR 1,064** at the upper estimate. See the [catalog notes](docs/catalog.md) for rate sources and limitations.

- Charikot and Sauraha assume two people per room, rounded up to whole rooms. Meal allowances cover one meal on a day trip, two on each overnight trip's arrival and departure days and three on intervening days.
- **Use private car outbound** sets `outbound` to `private_car` for Chitwan. Five people require two four-seat cars. The return still uses the separately priced bus.
- In Bhaktapur, Lumbini, Ghandruk and Langtang, open **Breakdown** on mobile to choose an entry fee. Select a rate only if the whole party qualifies. The API accepts an `entry_id` from `plan.entry_options`. Mixed or unconfirmed groups need a quote.
- **Within budget** requires every charge and an upper estimate within the limit. **May exceed budget** means the range crosses the limit. **Over budget** shows the minimum shortfall. **Incomplete estimate** excludes unknown charges from the subtotal and never counts them as free. A scheduling failure returns `unavailable` with a reason and no days.

## Phase 5 nearby stops and cheaper trips

For installations from earlier phases, follow the [upgrade steps](#upgrade-an-existing-checkout) before restarting both servers.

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

## Simulated estimates

Bandipur, Nagarkot, Ghandruk and Langtang use [versioned assumptions](backend/data/simulated_rates.v1.json) for scheduled costs when a usable rate or capacity is missing. These fixed NPR ranges are demonstration inputs. Verify prices and trekking arrangements before traveling. The [catalog notes](docs/catalog.md#simulated-pricing) document units and exclusions.

The API keeps the existing `incomplete` status for any simulation. New clients use `simulated` on the summary, charge groups and days to identify affected totals. The summary's `low` and `high` include the assumptions. Its `catalog_subtotal` excludes them, and `unresolved` names costs still missing. A charge's `simulation` records the range, unit and whether a price or capacity was assumed. Destination details keep the listed prices separate. Saved trips retain the original calculations.

The [16-profile comparison](docs/simulation-results.md) adds [four trekking cases](backend/data/trek_profiles.json) to the original 12 synthetic requests. Each request runs twice against the same catalog and model. The eight-route comparison disables both trek connections and removes the new rates from Bandipur and Nagarkot. The order alternates to limit warm-up effects. Timings measure the local FastAPI request after startup, including all three ranking methods. The comparison simulates the earlier configuration in the current code.

| Best Match | Eight routes | Ten routes |
| --- | ---: | ---: |
| Precision@3 | 0.3750 | 0.5000 |
| nDCG@3 | 0.7273 | 0.9348 |
| Displayed picks with missing charges | 37/47 | 28/47 |
| Picks using simulations | 0/47 | 17/47 |
| Complete picks within budget | 9/47 | 9/47 |
| Median request time in one local run | 126.8 ms | 128.3 ms |

These hand-graded cases include four requests aimed at the newly supported destinations. They measure repeatability and interest fit. They cannot establish real-world preference or pricing accuracy.

## Best Match evaluation

[Best Match](backend/recommendations.py) orders feasible schedules by a weighted score. The score is for comparing trips and does not estimate the probability of a booking.

| Signal | Weight | How it is calculated |
| --- | ---: | --- |
| AI Match | 40% | MiniLM cosine similarity clipped to the range 0–1 |
| Shared interests | 20% | Fraction of selected interests found in destination tags |
| Group budget | 15% | 1 if within budget, 0.5 if the range crosses the budget, 0.25 if incomplete but the known upper subtotal fits, otherwise 0 |
| Scheduled visits | 10% | Fraction of selected interests covered by the visits in this itinerary, counting each interest once |
| Trip length | 10% | Fraction of days with a scheduled event, including travel |
| Price completeness | 5% | Fraction of charge lines with a calculable total |

Simulated charges earn half credit for completeness. With simulated costs the budget component is 0.5 if the upper estimate fits, 0.25 if the range crosses the limit and zero above budget. If charges are still missing, the only credit is 0.125 when the simulated upper subtotal fits. Simulated trips never receive **Within budget** or appear as cheaper alternatives. Over-budget and partially priced trips can still appear with warnings. When MiniLM is offline, Best Match rescales the remaining weights to total 100% and requires at least one matching destination or scheduled activity tag.

### Previous six and eight-route comparison

The [comparison report](docs/hybrid-results.md) separates the original six profiles from [six additional synthetic trips](backend/data/planner_profiles.json), including the same nature request at two budgets. Interest grades were assigned from the catalog before scoring. These examples have no independent traveler ratings.

The previous evaluation compared the same responses with and without Bandipur and Nagarkot in both the candidates and the ideal rankings. On the original profiles, adding those two schedules raised Precision@3 from 0.4444 to 0.5556 for AI Match and from 0.3889 to 0.4444 for Best Match.

Across all 12 trips with eight routes, Best Match returned **8 of 35 cards** with complete estimates within budget, compared with **4 of 35** for AI Match. AI Match returned 18 interest matches and Best Match returned 15. The grades only measure interest fit. In one local run after startup, the 12 FastAPI test requests took a median of 115.7 ms and a maximum of 380.5 ms. The `--timings` flag prints timing separately from the reproducible report.

## Phase 6 verification and ranking evaluation

These historical results cover the original six routes before Best Match was added.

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

To reproduce the current [Best Match comparison](#simulated-estimates) and dependency checks, complete the [setup](#quick-start) with a fresh catalog and run from the repository root. An empty diff means the report matches.

```sh
cd backend
uv pip install -r requirements.txt
uv run --env-file ../.env python evaluate.py --timings | diff -u ../docs/simulation-results.md -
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

With the local API and Vite dev server running against a seeded test database, run the traveler browser tests in another terminal. The suite creates and removes a temporary traveler account. It uses the loopback address on port 5173 by default. Set `TRIPSATHI_TEST_PORT` to use another local port.

```sh
cd frontend
npx playwright install chromium
npm run test:e2e
```

The admin tests check guest and traveler denials, role changes, draft and cover privacy, publication, archive and restore, catalog validation, concurrent edits and forced sign-out. Test writes roll back. PostgreSQL can leave gaps in generated IDs.

The account integration tests roll back their PostgreSQL changes. They exercise registration, returning users, linking, session expiry, profile edits, password changes, account deletion and logout. They also verify that another user’s account and sessions stay intact. A temporary signing key stands in for Google’s public-key service so the verifier runs without a personal Google account.

The health tests use in-memory SQLite and simulate a connection failure. Catalog integration tests require the local migrated and seeded database. They exercise repeat imports in a temporary schema and read the live catalog through FastAPI. The planner tests cover capacity, budget boundaries, missing charges, conflicting starts, client-supplied totals and daily cost reconciliation. The live model check compares recommendation estimates with direct itinerary requests for all 160 profile and destination pairs.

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
| Best Match | Budget-aware recommendations and two new schedules | Compare three rankings across eight supported destinations and explain trip costs on each Best Match card | Complete |
| Simulated estimates | Four sets of fallback costs and two trekking routes | All ten destinations support itineraries and budget warnings distinguish simulated costs | Complete |
| Accounts | Email and Google sign-in and profile settings | A traveler can register, sign in, edit their profile, change their password, sign out and delete their account | Complete |
| Admin | Manage destination listings, rates and traveler sessions | Administrators can create, preview, publish, edit, archive and restore destinations, resolve missing prices and sign out travelers | Complete |
| 7 | Defense preparation | The documented walkthrough works after a clean restart with prepared data and model | Pending |
