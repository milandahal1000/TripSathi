# Phase 2 data review

The supplied CSV can support a budget estimate for every destination and seasonal recommendations for a corroborated pilot. On 10 December 2026, all 162 unique IDs joined to the catalog and all 19 original fields matched cell for cell. Every row supplied an ordered, positive NPR cost range and one label for each of the twelve months. The backend test suite repeats these checks against both files. [Planning CSV](TripSathi_Destinations_Cost_Seasonal.csv) · [Catalog](../data/destinations.csv)

| Input | Coverage | Use in Phase 2 |
| --- | ---: | --- |
| Estimated daily cost in NPR | 162 destinations, six distinct ranges | Use the high endpoint multiplied by trip length. Explanations show the range, daily estimate and estimated trip cost. |
| Monthly label | 1,113 Peak, 444 Shoulder, 387 Low(monsoon) | Keep the original label for every destination-month. Peak requires corroboration to qualify. |
| Destination-specific seasonal source | 12 destinations, 62 suitable months across them | Filter by the selected month. The other 1,882 destination-months have unknown suitability. All 162 catalog entries participate in the tag index. |
| Entry/permit data | 54 rows report a fee source | Keep in the source CSV. The recommender makes no separate fee or exchange-rate calculation. An absent fee is unknown. |

The cost basis describes travel-guide ranges. The CSV gives neither independently sourced daily quotations nor a redistribution license. The high endpoint is a planning assumption, so actual prices can exceed it. Visit duration in minutes remains unknown. The dataset cannot yet supply that constraint for itinerary planning.

## How to trace a seasonal decision

The source register gives a destination ID, the months supported by the published description, a reference, a URL and the retrieval date. For Koshi Tappu (D003), the CSV says April is Peak, while the tourism board recommends October through March. The importer keeps April unknown and admits March. When the traveler selects a month, unknown suitability excludes the destination even if the budget increases. With flexible dates the engine skips this check and labels seasonality as unevaluated. [Source register](../data/season_evidence.csv) · [Nepal Tourism Board park profiles](https://trade.ntb.gov.np/tourist-destination/park-reserves/)

## Verify the seed in PostgreSQL

Run from the repository root after `docker compose up -d --build --wait`.

```sh
docker compose exec -T database sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT count(*) AS destinations_with_estimates
FROM destinations WHERE estimated_daily_cost_npr IS NOT NULL;
SELECT count(*) AS months, count(*) FILTER (WHERE suitability = 'suitable') AS suitable,
       count(DISTINCT destination_id) FILTER (WHERE suitability = 'suitable') AS pilot_destinations,
       count(*) FILTER (WHERE suitability = 'suitable' AND month = 4) AS suitable_in_april
FROM destination_months;
SQL
```

On a fresh database the two queries return 162, then 1,944 / 62 / 12 / 7. A database with administrator edits can differ. Startup applies the planning seed once per destination. Clearing a seeded estimate through the admin API and running the importer again leaves that estimate cleared.
