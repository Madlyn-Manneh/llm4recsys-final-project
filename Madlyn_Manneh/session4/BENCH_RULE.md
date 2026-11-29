# Team 8 benchmark method: selection rule (written before any development score)

Madlyn Manneh, Team 8. Written 2026-11-29 (drafted with AI assistance; see the AI disclosure) and committed before `bench_variants.py dev` is run; the commit time is the record. The script is `bench_variants.py` in this folder; its SHA-256 is recorded in the commit message.

## What was known when this was written

- The public reference scores on the official set (Popularity, CBF, Latest buy 0.0642, Latest buy or sell, LLM Encoder, LLM Ranker) and the team's official LLM comparison runs, none of which is a candidate here.
- From a label-free self-test only: development cohort sizes (356, 429, 449 users) and how many users' top-10 lists differ from V0. No development or official score of V1 to V4 had been computed by anyone, including the AI tools used.
- V0 is Latest buy exactly; its official score is the public reference.

## Candidates (fixed; no others will be added)

All variants use only Buy events strictly before the cutoff, under the starter's row policy (exact duplicate rows removed, negative transaction IDs excluded, eligible assets only). Every list has 10 distinct eligible assets.

| Variant | Previously bought assets, in this order | Empty slots filled by |
| --- | --- | --- |
| V0 | latest Buy date (newest first), ties by ISIN (the starter's Latest buy) | all-time popularity (distinct past buyers), ties by ISIN |
| V1 | latest Buy date, ties by the user's Buy count (higher first), then ISIN | all-time popularity |
| V2 | as V0 | popularity over the 90 days before the cutoff (distinct buyers), ties by all-time popularity, then ISIN |
| V3 | as V1 | as V2 |
| V4 | recency-weighted Buy count: each Buy adds 0.5^(age in days / 90); ties by latest Buy date, then ISIN | as V2 |

The 90-day window and the 90-day half-life are fixed and will not be tuned.

## Development windows

- Users: the 500 official users in `users.txt`. In each window, keep those with an as-of profile and at least one eligible Buy before that window's cutoff. This is decided from pre-cutoff data only.
- Cutoffs 2021-03-01, 2021-05-01 and 2021-07-01, each with a 60-day label window (end exclusive 2021-04-30, 2021-06-30, 2021-08-30). All end before the official cutoff 2021-09-01.
- Metric: the starter's binary nDCG@10, mean over all cohort users in the window, with users who buy nothing scoring zero.

## Selection rule

1. A variant qualifies only if (a) its mean nDCG@10 over the three windows is strictly higher than V0's, and (b) it is strictly higher than V0 in at least two of the three windows.
2. Among qualifying variants, select the highest three-window mean. If two are exactly equal, select the lower-numbered (simpler) one.
3. If no variant qualifies, select V0.
4. The result is final. No new variant, parameter or window is added after the development scores are seen.

## Official run

The selected variant is run once at cutoff 2021-09-01 on the 500 official users. `predictions.csv` is checked and scored with the instructor's `fkn_final_evaluate.py`. That score is reported as is, and is not used to change the choice. Generation time (data loading, ranking and writing; no training) is recorded for the tie-break. Whether this file becomes the team's submission is a team decision.
