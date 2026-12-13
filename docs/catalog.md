# Travel catalog

The [seed snapshot](../backend/data/catalog.json) contains only the five catalog sheets of *TripSathi Nepal Travel Data.xlsx* and the source check date from the Budget sheet, 13 December 2026. The [coverage notebook](../output/jupyter-notebook/catalog-coverage.ipynb) checks the links and counts. A row represents one workbook option, so a single attraction can have several visitor tariffs.

| Records | Count | How to interpret them |
| --- | ---: | --- |
| Destinations | 10 | D01–D10 map the workbook base names to stable IDs. |
| Nearby places | 24 | The 33 links expand ranges such as A01–A04 into individual IDs. A link describes a related option and does not require purchasing every option. |
| Transport | 29 | The 35 ordered legs identify origins and endpoints. A multi-leg price applies once to the option. |
| Activities and fees | 48 | Admission categories, durations and package inclusions vary. A permit may have no visit time. |
| Stays and meals | 28 | 24 H records cover lodging and 4 M records cover food. Some are benchmarks or demo allowances. |
| Prices | 105 | 39 need a quote. A10 is the single explicit zero and assumes a self-guided walk. |

## Reading the API

Each option joins to its price by the same ID. The API returns the price fields alongside the option. `low` and `high` are whole NPR amounts. A blank `low` remains null and requires a quote. Check `evidence`, `charge_unit`, `visitor_category` and `notes` before using any rate. An advertised starting price can have identical bounds. The source notes retain original foreign amounts. The workbook reports NPR 148.18 per USD and NPR 160.65 per EUR using [Nepal Rastra Bank](https://www.nrb.org.np/forex/) selling rates. No live currency conversion runs during import.

Each route leg uses its transport ID and position as its key. Departure times are Nepal local time. The origin and endpoint of a tariff line describe the listed route only. Confirm direction and inclusions before treating it as a scheduled service. A missing time stays null. There are 18 legs without minute estimates, 28 activity or fee rows without durations and 16 nearby places without travel or visit times.

## Charikot from Kathmandu (D01)

| Priority | Evidence | Remaining work |
| --- | --- | --- |
| Required for Kalinchowk | T05 covers Charikot to Kuri and back, with an allowance of 60–120 minutes each way. [Kalinchowk Darshan](https://kalinchowkdarshan.com.np/) identifies the approach. | Obtain a return 4WD quote including passenger capacity, wait time and road conditions. A [shared jeep seat estimate](https://jprtravel.com/kalinchowk-tour-guide/) covers a different unit and direction. Leave the private transfer total incomplete. |
| Required for timing | T01 uses the [provincial fare](https://molet.bagamati.gov.np/content/60/notification-regarding-fare-determination-adjustment-of-public-vehicles/) of NPR 1,069. T02 uses the same amount as a return estimate. Each direction allows 6–8 hours. | Confirm the return fare, both departure times and boarding points. |
| Required for the summit | [A01–A03](https://kalinchowkdarshan.com.np/tickets) are alternative return tickets. The 12 minutes cover the rides. A04 allows 60 minutes uphill on foot. | Confirm operating hours, queue and temple time, any access fees and the hiking descent. Keep the road transfer separate. |
| Other stops | A05 and A06 have planning durations. T06 ends at a municipal point. | Check admission, the actual Shailung trailhead, guide charges and the return leg. |

## Chitwan via Sauraha (D02)

| Priority | Evidence | Remaining work |
| --- | --- | --- |
| Arrival and return | T07 and T09 are [outbound bus samples](https://12go.asia/en/travel/kathmandu/sauraha). T08 and T10 are [independent return samples](https://12go.asia/en/travel/sauraha/kathmandu). | Confirm date-specific fares, stop locations and transfers. T13 stops in Narayangadh. The 20 minutes on T12 cover only the flight to Bharatpur. |
| Safari day | [A14](https://chitwansafari.com/tours/chitwan-jeep-safari-half-day), [A15](https://chitwansafari.com/tours/chitwan-safari-day-tour) and [A16](https://chitwansafari.com/tours/chitwan-full-day-jeep-safari) include park entry. The API carries their published starts and group limits checked on 14 December 2026. | Avoid adding A07–A09 again when entry is included. A15 needs a full day with a variable finish around sunset. Keep its exact minutes null. Confirm meal coverage and meeting point. |
| Optional outings | A11–A13 need quotes. The [A17 canoe information](https://chitwansafari.com/safaris/canoe-safari) describes only part of the combined activity. | Obtain transport and admission prices, start times, total duration and any separate park permit. |

## Overnight costs for both demos

H09 and H10 are room allowances of NPR 1,800–2,600 per night. M02 and M03 are meal allowances of NPR 300–600 per traveler per meal. The Budget sheet assumes two people per room for illustration. Verify occupancy, taxes, dates and meal inclusions before quoting a party total. Keep advertised area minima and private-room listings separate from bookable room quotes.

## Verification on 14 December 2026

In a clean PostgreSQL schema, two upgrades to head and two seed runs produced the counts above. The second import used the original workbook. All eight tables matched the parsed workbook, including IDs, prices and nulls. A downgrade to base followed by another upgrade and seed succeeded in the isolated schema. Alembic reported no pending schema changes.

All 14 backend tests, both PostgreSQL integration tests and the frontend build passed. The live HTTP check returned ten profiles and all ten detail pages. It returned 404 for D99 and 422 for a malformed ID. An isolated repeat import retained a manually edited description. These checks verify the catalog structure and import behavior. Only the additional safari schedules received an independent check against the operator during this phase.
