# TripSathi recommendation comparison

Model `sentence-transformers/all-MiniLM-L6-v2` at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`.

See the [evaluation procedure](../README.md#best-match-evaluation) and [original six-route report](ranking-results.md).
Grades measure interest fit. Budget percentages use displayed cards, including those with incomplete prices in the denominator.
Reach counts distinct destinations in the top three across the group.

## Original profiles

| Routes | Method | P@3 | nDCG@3 | Cards | Within budget | Incomplete | Reach |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | AI Match | 0.4444 | 0.8333 | 18 | 11.1% | 83.3% | 5 |
| 6 | Shared Interests | 0.3889 | 0.7197 | 17 | 11.8% | 88.2% | 6 |
| 6 | Best Match | 0.3889 | 0.7705 | 18 | 16.7% | 83.3% | 6 |
| 8 | AI Match | 0.5556 | 0.9724 | 18 | 11.1% | 83.3% | 6 |
| 8 | Shared Interests | 0.5000 | 0.7875 | 18 | 11.1% | 88.9% | 7 |
| 8 | Best Match | 0.4444 | 0.8094 | 18 | 16.7% | 83.3% | 7 |

### Eight-route picks

| Profile | AI Match | Shared Interests | Best Match |
| --- | --- | --- | --- |
| wildlife-group | D02, D03, D04 | D02, D01, D03 | D02, D03, D01 |
| shrine-hike | D01, D04, D03 | D01, D03, D04 | D01, D03, D05 |
| old-town | D07, D04, D02 | D07, D04, D08 | D07, D01, D08 |
| lakeside | D03, D02, D04 | D02, D03, D01 | D02, D03, D01 |
| buddhist-heritage | D05, D03, D04 | D01, D05, D07 | D05, D08, D07 |
| mountain-villages | D04, D01, D03 | D01, D02, D04 | D02, D01, D04 |

### Full catalog before schedule filtering

| Method | P@3 | nDCG@3 |
| --- | ---: | ---: |
| AI Match | 0.7778 | 0.9604 |
| Shared Interests | 0.5556 | 0.8160 |

## Additional profiles

| Routes | Method | P@3 | nDCG@3 | Cards | Within budget | Incomplete | Reach |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | AI Match | 0.3333 | 0.8333 | 16 | 18.8% | 75.0% | 6 |
| 6 | Shared Interests | 0.3333 | 0.7366 | 14 | 28.6% | 64.3% | 6 |
| 6 | Best Match | 0.2778 | 0.7689 | 16 | 31.2% | 62.5% | 6 |
| 8 | AI Match | 0.4444 | 1.0000 | 17 | 11.8% | 82.4% | 7 |
| 8 | Shared Interests | 0.3889 | 0.8965 | 16 | 18.8% | 75.0% | 8 |
| 8 | Best Match | 0.3889 | 0.9500 | 17 | 29.4% | 64.7% | 8 |

### Eight-route picks

| Profile | AI Match | Shared Interests | Best Match |
| --- | --- | --- | --- |
| day-viewpoint | D06, D07 | D06 | D06, D07 |
| hill-bazaar | D04, D01, D07 | D04, D07, D08 | D01, D04, D02 |
| nature-tight | D02, D03, D04 | D02, D01, D03 | D02, D01, D03 |
| nature-flexible | D02, D03, D04 | D02, D01, D03 | D02, D01, D03 |
| large-group | D03, D04, D06 | D03, D01, D04 | D03, D01, D04 |
| mithila | D08, D06, D01 | D05, D07, D08 | D08, D05, D07 |

### Full catalog before schedule filtering

| Method | P@3 | nDCG@3 |
| --- | ---: | ---: |
| AI Match | 0.5000 | 0.8964 |
| Shared Interests | 0.5000 | 0.7271 |
