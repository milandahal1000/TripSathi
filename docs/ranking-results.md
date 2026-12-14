# TripSathi ranking results

Model `sentence-transformers/all-MiniLM-L6-v2` at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`.

See the [test conditions](../README.md#phase-6-verification-and-ranking-evaluation) and [synthetic profiles](../backend/data/reference_profiles.json).

## Planner cards

| Profile | MiniLM picks | P@3 | nDCG@3 | Tag picks | P@3 | nDCG@3 |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| wildlife-group | D02, D03, D07 | 0.3333 | 1.0000 | D02, D01, D03 | 0.3333 | 1.0000 |
| shrine-hike | D01, D03, D05 | 0.6667 | 1.0000 | D01, D03, D05 | 0.6667 | 1.0000 |
| old-town | D07, D02, D03 | 0.3333 | 1.0000 | D07, D08 | 0.3333 | 1.0000 |
| lakeside | D03, D02, D07 | 0.6667 | 1.0000 | D02, D03, D01 | 0.6667 | 0.7967 |
| buddhist-heritage | D05, D03, D07 | 0.6667 | 1.0000 | D01, D05, D07 | 0.3333 | 0.5213 |
| mountain-villages | D01, D03, D02 | 0.0000 | 0.0000 | D01, D02, D05 | 0.0000 | 0.0000 |
| **Mean** |  | **0.4444** | **0.8333** |  | **0.3889** | **0.7197** |

## Full catalog

| Profile | MiniLM picks | P@3 | nDCG@3 | Tag picks | P@3 | nDCG@3 |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| wildlife-group | D02, D09, D10 | 0.6667 | 0.9639 | D02, D01, D03 | 0.3333 | 0.8262 |
| shrine-hike | D01, D04, D03 | 0.6667 | 0.8344 | D01, D03, D04 | 0.6667 | 0.9073 |
| old-town | D07, D09, D04 | 0.6667 | 0.9639 | D07, D04, D05 | 0.6667 | 1.0000 |
| lakeside | D03, D02, D09 | 0.6667 | 1.0000 | D02, D03, D10 | 0.6667 | 0.7967 |
| buddhist-heritage | D05, D03, D10 | 1.0000 | 1.0000 | D01, D05, D07 | 0.3333 | 0.4582 |
| mountain-villages | D09, D10, D04 | 1.0000 | 1.0000 | D09, D10, D01 | 0.6667 | 0.9073 |
| **Mean** |  | **0.7778** | **0.9604** |  | **0.5556** | **0.8160** |
