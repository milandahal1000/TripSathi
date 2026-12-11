# Phase 4 evaluation protocol

Approved by Milan on 11 December 2026, before collection. FR9 in-app ratings measure how well a recommended destination fits the traveler's interests on a whole 0–5 star scale. Each account can revise its own rating for a destination. The survey below collects separate, profile-specific judgments.

1. Target 20 consenting travelers, one anonymous profile per traveler. Explain the academic purpose, voluntary participation and intended aggregate reporting before consent. Use random profile IDs. Record interests, trip length, total NPR budget range and travel month. Exclude names, account IDs, contact details and access tokens from the research dataset.
2. Before collection, record the dataset revision, index fingerprint, ranker versions and the common filter, relaxation and tie-break settings. Run both rankers on each identical profile and candidate pool. Build the deduplicated union of their top ten results. Shuffle it with a recorded per-profile seed. Present the same neutral destination information and hide ranker labels, order and scores.
3. Ask “How well does this destination fit the trip you described?” Use 0 (no fit) through 5 (excellent fit). Count 3, 4 and 5 as relevant for precision. For NDCG use the whole 0–5 judgment. Allow participants to skip or withdraw. An unjudged destination has a missing value.
4. Evaluate at k = 3, 5 and 10 on fully judged profiles. Report consented, completed, excluded and empty-pool profile counts, pool sizes and judgment coverage. Keep empty pools visible in the report and separate from scored profiles. Document any shortfall from the target.
5. Compute precision with denominator k. Missing ranked slots contribute no hits. For NDCG, use gains `2^stars - 1`, log-base-two discounts and the ideal ordering of the same judged union. Report zero for an all-zero ideal score and count such profiles. Report both rankers' per-profile and macro-average scores. Record any protocol amendment before using new results.

Account ratings and synthetic QA examples are excluded from the consented survey dataset. Phase 5 will implement the metrics and report observed results.
