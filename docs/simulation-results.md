# TripSathi recommendation comparison

Model `sentence-transformers/all-MiniLM-L6-v2` at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`.

See the [evaluation procedure](../README.md#simulated-estimates) and [previous eight-route report](hybrid-results.md).
Grades measure interest fit. Percentages use displayed cards. Only trips without simulated or missing costs can count as within budget. Simulated and missing costs can overlap.
Reach counts distinct destinations in the top three across the group.

## All profiles

| Routes | Method | P@3 | nDCG@3 | Cards | Within budget | Missing costs | Simulated | Reach |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | AI Match | 0.4583 | 0.8546 | 47 | 10.6% | 85.1% | 0.0% | 8 |
| 8 | Shared Interests | 0.3750 | 0.6799 | 46 | 13.0% | 84.8% | 0.0% | 8 |
| 8 | Best Match | 0.3750 | 0.7273 | 47 | 19.1% | 78.7% | 0.0% | 8 |
| 10 | AI Match | 0.5625 | 0.9634 | 47 | 10.6% | 61.7% | 42.6% | 10 |
| 10 | Shared Interests | 0.4583 | 0.7706 | 46 | 10.9% | 67.4% | 30.4% | 10 |
| 10 | Best Match | 0.5000 | 0.9348 | 47 | 19.1% | 59.6% | 36.2% | 10 |

## Original profiles

| Routes | Method | P@3 | nDCG@3 | Cards | Within budget | Missing costs | Simulated | Reach |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | AI Match | 0.5556 | 0.9724 | 18 | 11.1% | 83.3% | 0.0% | 6 |
| 8 | Shared Interests | 0.5000 | 0.7875 | 18 | 11.1% | 88.9% | 0.0% | 7 |
| 8 | Best Match | 0.4444 | 0.8094 | 18 | 16.7% | 83.3% | 0.0% | 7 |
| 10 | AI Match | 0.6111 | 0.9724 | 18 | 11.1% | 61.1% | 38.9% | 7 |
| 10 | Shared Interests | 0.5000 | 0.8419 | 18 | 11.1% | 77.8% | 16.7% | 8 |
| 10 | Best Match | 0.5000 | 0.8927 | 18 | 16.7% | 72.2% | 22.2% | 9 |

### Ten-route picks

| Profile | AI Match | Shared Interests | Best Match |
| --- | --- | --- | --- |
| wildlife-group | D02, D03, D04 | D02, D01, D03 | D02, D06, D03 |
| shrine-hike | D01, D04, D03 | D01, D03, D04 | D01, D03, D05 |
| old-town | D07, D04, D02 | D07, D04, D08 | D07, D01, D08 |
| lakeside | D03, D02, D09 | D02, D03, D01 | D02, D03, D09 |
| buddhist-heritage | D05, D03, D09 | D01, D05, D07 | D05, D08, D07 |
| mountain-villages | D09, D04, D01 | D09, D01, D02 | D09, D04, D02 |

### Full catalog before schedule filtering

| Method | P@3 | nDCG@3 |
| --- | ---: | ---: |
| AI Match | 0.7778 | 0.9604 |
| Shared Interests | 0.5556 | 0.8160 |

## Additional profiles

| Routes | Method | P@3 | nDCG@3 | Cards | Within budget | Missing costs | Simulated | Reach |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | AI Match | 0.4444 | 1.0000 | 17 | 11.8% | 82.4% | 0.0% | 7 |
| 8 | Shared Interests | 0.3889 | 0.8965 | 16 | 18.8% | 75.0% | 0.0% | 8 |
| 8 | Best Match | 0.3889 | 0.9500 | 17 | 29.4% | 64.7% | 0.0% | 8 |
| 10 | AI Match | 0.4444 | 1.0000 | 17 | 11.8% | 41.2% | 41.2% | 7 |
| 10 | Shared Interests | 0.3889 | 0.8965 | 16 | 18.8% | 56.2% | 18.8% | 8 |
| 10 | Best Match | 0.3889 | 0.9798 | 17 | 29.4% | 35.3% | 29.4% | 8 |

### Ten-route picks

| Profile | AI Match | Shared Interests | Best Match |
| --- | --- | --- | --- |
| day-viewpoint | D06, D07 | D06 | D06, D07 |
| hill-bazaar | D04, D01, D07 | D04, D07, D08 | D04, D01, D02 |
| nature-tight | D02, D03, D04 | D02, D01, D03 | D02, D01, D03 |
| nature-flexible | D02, D03, D04 | D02, D01, D03 | D02, D01, D04 |
| large-group | D03, D04, D06 | D03, D01, D04 | D03, D06, D04 |
| mithila | D08, D06, D01 | D05, D07, D08 | D08, D05, D07 |

### Full catalog before schedule filtering

| Method | P@3 | nDCG@3 |
| --- | ---: | ---: |
| AI Match | 0.5000 | 0.8964 |
| Shared Interests | 0.5000 | 0.7271 |

## Trekking profiles

| Routes | Method | P@3 | nDCG@3 | Cards | Within budget | Missing costs | Simulated | Reach |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | AI Match | 0.3333 | 0.4599 | 12 | 8.3% | 91.7% | 0.0% | 5 |
| 8 | Shared Interests | 0.1667 | 0.1934 | 12 | 8.3% | 91.7% | 0.0% | 5 |
| 8 | Best Match | 0.2500 | 0.2701 | 12 | 8.3% | 91.7% | 0.0% | 5 |
| 10 | AI Match | 0.6667 | 0.8948 | 12 | 8.3% | 91.7% | 50.0% | 5 |
| 10 | Shared Interests | 0.5000 | 0.4747 | 12 | 0.0% | 66.7% | 66.7% | 5 |
| 10 | Best Match | 0.6667 | 0.9305 | 12 | 8.3% | 75.0% | 66.7% | 5 |

### Ten-route picks

| Profile | AI Match | Shared Interests | Best Match |
| --- | --- | --- | --- |
| ghandruk-pair | D09, D03, D01 | D01, D04, D06 | D09, D04, D01 |
| ghandruk-group | D03, D09, D01 | D01, D04, D06 | D09, D04, D01 |
| langtang-solo | D10, D09, D02 | D09, D10, D01 | D10, D02, D09 |
| langtang-group | D10, D09, D02 | D09, D10, D01 | D10, D09, D02 |

### Full catalog before schedule filtering

| Method | P@3 | nDCG@3 |
| --- | ---: | ---: |
| AI Match | 0.6667 | 0.8948 |
| Shared Interests | 0.5000 | 0.4747 |
