# Phase 3 itinerary planning

A signed-in traveler chooses ranked destinations, a starting location, an on-site visit duration when needed, and an all-inclusive daily allowance. TripSathi builds a transient itinerary and returns a reason for every omitted selection. The server looks up the current active destinations and recalculates eligibility and fit from the submitted recommendation profile. Phase 4 adds saving from this preview. [Saved trips and ratings](phase4-traveler.md) [Approved planning rules](decisions.md#plan-01--daily-schedule-driving-and-expense-rules-2026-12-10)

## Try the supplied catalog

1. Sign in and request recommendations for **April**, **trekking**, **2 days**, maximum total budget **NPR 50,000**.
2. Select **Rara Lake** and choose **Plan selected stops**. Type **Rara Lake** in **Starting point** and select the catalog destination. This example assumes you are already there.
3. Enter **90** visit minutes, **NPR 2,500** daily allowance, and leave the daily limit at **8 hours**. Generate the itinerary. Rara fits on day one with zero driving. Day two has no visits. The expense estimate is **NPR 5,000** for both days.
4. Go back and also select **Khaptad National Park**. Give it a visit duration. With routing unconfigured the planner can still schedule Rara, and it explains the missing route to Khaptad. A higher allowance of **NPR 25,001** per day exceeds the original cap and produces an infeasible plan.

The default checkout uses the ports documented in the README. The separate local Phase 3 review stack uses web port 15183 and API port 18083.

## Inputs and data coverage

- All 162 active destinations in the checked catalog have coordinates. None has a stored visit duration in minutes. The UI accepts a traveler's planned duration. Administrators can also populate the existing catalog field. The response identifies each duration as traveler-entered or catalog-supplied. Typical stay in days measures a different quantity.
- The supplementary workbook has destination names, tags, province and interest ratings. It supplies no route times, visit minutes or itemized expenses. It was inspected without importing it into the catalog.
- A specific travel month is required to generate a season-checked plan. A stop must still qualify for the underlying recommendation profile. The planner then checks the all-inclusive allowance against the **original** cap. The estimate covers food, lodging, transportation and fees once per trip day. Unscheduled days still count. It gives no itemized prices.
- Generation accepts 1–20 distinct selections and 1–31 trip days per request to bound the insertion search and simultaneous route work. The server accepts a daily limit of 1–1,440 minutes. The form defaults to eight hours. Omitted durations, inactive destinations, missing coordinates and missing road connections produce explicit omission reasons.

## Finding a starting point by name

Type a settlement or destination, such as **Kathmandu** or **Rara Lake**. The suggestions distinguish settlements from catalog landmarks and show the area. A unique exact name can be submitted directly. For places sharing a name, choose a suggestion or add the district after a comma, such as **Bhojpur, Banke**. A city name denotes its gazetteer point. Street addresses and places absent from both sources require a nearby named place.

The authenticated `GET /api/v1/itineraries/starting-places?q=Kathmandu` endpoint searches active catalog destinations with coordinates and a bundled extract of 8,078 Nepal settlements with a known district. It returns up to ten matches. Exact names precede prefixes. Recorded population orders equally matched settlements. The browser passes the chosen longitude and latitude to the existing planner. Place search runs locally even when the driving service is unavailable.

The settlement extract adapts GeoNames’ Nepal dump of 10 December 2026 (CC BY 4.0). It retains populated places and administrative seats with district information, coordinates, population and selected alternate names, including available Devanagari spellings. To regenerate it from the downloaded archive, run `python backend/scripts/extract_starting_places.py NP.zip > backend/app/services/itineraries/nepal_places.csv` from the repository root. The source archive SHA-256 was `4e9f46a212197bb1e6f80ba9332261cf034ec6f2177b30288c68db07b6bf9279`. [GeoNames Nepal download](https://download.geonames.org/export/dump/NP.zip) · [Source fields](https://download.geonames.org/export/dump/readme.txt) · [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/)

## Algorithm and comparison

1. Index each selected stop's score using the current recommendation result. Ask OpenRouteService for directed road times and distances between the distinct positions. Round each leg up to whole minutes and metres. Identical coordinates need zero driving.
2. Start with empty days. For each remaining stop, try every insertion position on existing days and the first empty day. Empty days are interchangeable because they consume the same allowance and preserve the overnight position. Recheck the complete candidate schedule, including the following day's departure point.
3. Among feasible insertions, choose the highest fit, then the least additional driving time, then destination ID, day and position. Keep the best insertion and repeat until no stop fits. Return daily starts, ordered visits, driving/visit totals, estimated expenses and omissions.
4. Classify the result as complete, partial or infeasible. A routing outage can leave visits at the starting position feasible. A road geometry outage can leave measured time and distance intact. The map draws a route line only when the directions service supplied its geometry.

The test oracle enumerates every ordered subset and every way to split that subset into days. It calculates the optimum separately from the greedy search. The table shows synthetic test cases. Timings in microseconds come from one local run on 10 December 2026 and include only the in-memory algorithms. All three greedy outputs had zero observed constraint violations. Run `uv run --frozen pytest -q -s tests/test_itinerary_planner.py` from `backend/` to print the fit scores and measured runtimes.

| Fixture | Greedy fit | Optimal fit | Gap | Greedy (µs) | Exhaustive (µs) |
| --- | ---: | ---: | ---: | ---: | ---: |
| One 100-minute day, one 90-minute visit competing with two 50-minute visits | 0.90 | 1.20 | 0.30 | 22.7 | 18.9 |
| Two 60-minute days, second day starts at the first day's last stop | 1.70 | 1.70 | 0.00 | 14.8 | 15.0 |
| Same directed routes, second visit exceeds the time left | 0.90 | 0.90 | 0.00 | 11.9 | 13.2 |

## Local routing without an API key

The optional Compose overlay runs [OpenRouteService](https://giscience.github.io/openrouteservice/run-instance/running-with-docker) on the private Docker network. It builds a driving graph from the [Geofabrik Nepal extract](https://download.geofabrik.de/asia/nepal.html) of [OpenStreetMap](https://www.openstreetmap.org/copyright). Map tiles still require an internet connection.

1. From the repository root, download the road data once. Use a trusted PBF file. The example below verifies the 11 December 2026 extract used for testing. If that dated extract expires, download the current extract from Geofabrik, check its published checksum and save it at the same path.

   ```bash
   mkdir -p .routing
   curl -fL --retry 3 https://download.geofabrik.de/asia/nepal/nepal-261211.osm.pbf -o .routing/nepal.osm.pbf
   echo 'f90a5fd334c2fd417e724ff3774bef449e5cd60bde57d9d850e7efa760ef5357  .routing/nepal.osm.pbf' | sha256sum -c -
   ```

2. Add `COMPOSE_FILE=compose.yaml:compose.routing.yaml` to the private root `.env` on Linux or macOS. On Windows use a semicolon between filenames. Set `ORS_NEPAL_FILE` only if the extract is stored at another path. Keep these settings for future starts. The backend uses the private instance whenever the overlay is enabled and sends no API key.
3. Run `docker compose up -d --build --wait`. Allow several minutes on first launch. The JVM heap limit is 2 GiB and the graph persists in the `nepal_graphs` volume. Check `docker compose logs --tail 20 routing` or `docker compose ps`. The backend waits for the routing health check. Do not use `down --volumes` to refresh roads, as this would delete the database too.
4. Sign in and request November, two days, NPR 50,000 maximum and cultural interests. Select **Shivapuri Nagarjun National Park** and **Chitwan National Park (Sauraha)**. Start in **Kathmandu**. Set four hours per day, 70 visit minutes each and NPR 2,000 daily allowance. Generate, switch between Full trip and each day, save and reopen the trip.

The matrix provides driving estimates for the schedule. Directions returns the roads for each day's ordered stops. The local search allows a road within 2 km of a landmark, matching the matrix limit. Driving estimates exclude the walk from that road. A site with no reachable road, such as the Rara Lake point in this extract, stays unscheduled unless the traveler already starts there. Missing lines are never filled with straight segments. Saved plans retain the original geometry. Generate a new plan to get directions for a previously unrouted trip.

## Routing configuration and API

For hosted routing without the local overlay, set `ORS_API_KEY` in the checkout's private `.env`, then run `docker compose up -d backend`. Compose supplies the key only to the backend. TripSathi calls the HeiGIT driving matrix and directions services using HTTPS with an eight-second socket timeout. Successful responses use a bounded, process-local cache in 15-minute intervals. Null matrix cells remain unavailable. Coordinates use longitude followed by latitude. Map tiles come from OpenStreetMap with visible attribution. [OpenRouteService endpoint migration](https://ask.openrouteservice.org/t/deprecating-api-openrouteservice-org-in-favour-of-api-heigit-org/7912/) · [Matrix documentation](https://giscience.github.io/openrouteservice/api-reference/endpoints/matrix/) · [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/)

Send the following JSON to `POST /api/v1/itineraries/generate` with a traveler bearer token. The API returns 401 for a missing session and 422 for invalid input such as duplicate selections. The response includes separate drive and visit minutes, road distance in metres, a cost estimate for each day and the trip, and any routing messages.

```json
{
  "profile": {
    "budget_min_npr": 0,
    "budget_max_npr": 50000,
    "trip_days": 2,
    "travel_month": 4,
    "interests": ["trekking"]
  },
  "origin": [82.0833, 29.5333],
  "daily_limit_minutes": 480,
  "daily_allowance_npr": "2500",
  "visits": [{"destination_id": "D048", "visit_minutes": 90}]
}
```


## Verification evidence

| Chromium viewport | Original Phase 3 builder, before place-name search | Partial itinerary during a routing outage |
| --- | --- | --- |
| Desktop, 1440 × 1000 | [Builder](evidence/phase3/desktop-builder.jpg) | [Itinerary and map](evidence/phase3/desktop-result.jpg) |
| Mobile, 390 × 844 | [Builder](evidence/phase3/mobile-builder.jpg) | [Day-by-day result](evidence/phase3/mobile-result.jpg) |

The screenshots use the seeded PostgreSQL catalog. Keyboard Space selected a destination and Enter opened the builder. Focus moved to the itinerary heading after generation. A new recommendation search cleared the previous selections. Both viewports displayed the result without horizontal overflow or browser console errors.

A separate browser check used the same API and database with a synthetic routing provider. Two days with one hour each accommodated 60 minutes at the starting point on day one and a fixture drive of 20 minutes plus a 40-minute visit on day two. The map rendered the supplied line. Those fixture times are solely for testing. A successful hosted driving response still needs a configured OpenRouteService key.

To repeat the automated checks, run the following commands from their respective directories.

```sh
# backend/
uv run --frozen pytest -q
uv run --frozen ruff check .
uv run --frozen ruff format --check .

# frontend/ (Node 24)
npm ci
npm test
npm run lint
npm run build
```
