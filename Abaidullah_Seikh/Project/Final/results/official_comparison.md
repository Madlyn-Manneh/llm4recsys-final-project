# Official repeat-first comparison

**Comparison only, not the team submission. Fixed V2; no official-score tuning.**

## Protocol and scoring gates

- official_50_protocol_hash_equal: **True**
- official_50_protocol_no_differing_fields: **True**
- eligible_assets_785: **True**
- buyers_71: **True**
- users_same_order: **True**
- frozen_candidates_50_distinct_per_user: **True**
- four_baselines_match_all_and_buyers_4dp: **True**
- A_matches_all_and_buyers_4dp: **True**
- C_matches_all_and_buyers_4dp: **True**
- raw_matches_all_and_buyers_4dp: **True**

Python: **3.14.4**; Rustam: **3.11.5**.
Authoritative candidates: Rustam frozen top 50. Reconstruction differences are informational.
Candidate diagnostics: {"ordered_match": 481, "same_set_different_order": 18, "different_set": 1}.
Gate 5 used strict starter CLI scoring with unchanged rankings and outputs-only protocol-hash adaptation.
Pipeline hash (not a gate): `350165674ae34fbc8cad25051ee86eeae5930690bd96b4f6c65b6ef0af8e629d`.

## Results

| Method | All 500 nDCG@10 | 71 buyers nDCG@10 | Invalid saved | Supplied fallbacks | Generation s | Rule s |
|---|---:|---:|---:|---:|---:|---:|
| A | 0.0370 | 0.2606 | 0 | 4 | 58.750372 | 0.000000 |
| C | 0.0337 | 0.2373 | 0 | 2 | 239.153070 | 0.000000 |
| raw | 0.0345 | 0.2433 | 0 | 2 | 63.690428 | 0.000000 |
| A+R | 0.0416 | 0.2927 | 0 | 4 | 58.750372 | 0.014213 |
| C+R | 0.0400 | 0.2814 | 0 | 2 | 239.153070 | 0.015792 |
| B1 | 0.0608 | 0.4285 | 0 | 4 | 58.750372 | 0.163431 |
| C+R-all | 0.0594 | 0.4183 | 0 | 2 | 239.153070 | 0.163423 |
| latest_buy | 0.0642 | 0.4523 | 0 | 0 | n/a | 0.000000 |
| latest_buy_or_sell | 0.0619 | 0.4358 | 0 | 0 | n/a | 0.000000 |
| popularity | 0.0201 | 0.1413 | 0 | 0 | n/a | 0.000000 |
| cbf | 0.0351 | 0.2475 | 0 | 0 | n/a | 0.000000 |
| Ranker | 0.0337 | 0.2375 | 0 | 133 | 261.887099 | 0.000000 |

B1 = A+R-all. Generation time is recorded source-arm time; C includes summary generation
and ranking. No generation was run here. Supplied fallbacks are already valid CBF rankings;
invalid saved counts describe validation of supplied rankings, not unrecoverable model text.

## Paired counts among buyers

| Comparison | Improved | Unchanged | Worsened |
|---|---:|---:|---:|
| B1 vs latest_buy | 20 | 33 | 18 |
| B1 vs A | 33 | 30 | 8 |
| C+R-all vs C | 34 | 31 | 6 |
| A+R vs A | 15 | 48 | 8 |

## Repeat coverage

- buyers: **71**
- repeat_buyers: **48**
- repeat_buyers_with_repeat_in_frozen50: **28**
- repeat_user_asset_pairs: **107**
- repeat_user_asset_pairs_in_frozen50: **40**
- distinct_repeat_assets: **52**
- distinct_repeat_assets_reachable_for_at_least_one_repeat_buyer: **23**

Asset coverage is primarily counted as distinct user–asset pairs, because each user
has a different frozen pool. Global distinct-asset counts are separately labeled.
B1 top-10 CBF-fill users: **0**; among candidate nonmatches: **0**.
A promoted historical repeat outside the pool is not a CBF-fill item.

## Development overlap and window checks

| Cohort | Size | Official overlap | Same cutoff | Same horizon | Both same |
|---|---:|---:|---|---|---|
| main_200 | 200 | 100 | False | False | False |
| block_201_300 | 100 | 100 | False | False | False |
| block_301_400 | 100 | 100 | False | False | False |

Official users in the development union: **300**.

## Clean comparison

Excludes the union of all three development cohorts: **200 users**, **22 buyers**.

| Method | All clean users nDCG@10 | Clean buyers nDCG@10 |
|---|---:|---:|
| B1 | 0.0478 | 0.4341 |
| latest_buy | 0.0568 | 0.5166 |
| C+R-all | 0.0442 | 0.4014 |
| A+R-all | 0.0478 | 0.4341 |

B1 versus Latest buy paired clean-buyer counts: {"improved": 5, "unchanged": 9, "worsened": 8}.

## Validation

B1 format validated with starter `validate_ranking`: **True**.
Prediction files: 5,000 data rows each, 500 users, ranks 1–10, distinct eligible IDs.
Evaluator: **not run, evaluator not on this machine**.
Rule-source SHA-256: `e1401a71475dcd50c0db56f01284f0086e76a6d12f1e0d9846c1a088a067c437`.
Plan SHA-256: `5461ac1165ba67309b49b55ee8bf3d8cdfa2ba2f483d137b61fbce866add1d12`.
Protected input hashes unchanged: **True**. No models, significance tests, or commits.
