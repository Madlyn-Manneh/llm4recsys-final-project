# Team 8 final method: selection rule (written before any development score)

Madlyn Manneh, Team 8. Written 12 December 2026 and committed before `team8_fill.py dev` is run; the commit time is the record. The script is `team8_fill.py` in this folder; its SHA-256 is in the commit message. Drafted with AI assistance (see the AI disclosure).

## Question

The submitted draft method, V4, puts a user's previously bought assets first (ordered by a recency-weighted Buy count) and fills any remaining slots with recent popularity. On the final 433-user benchmark every user buys at least 3 distinct assets in the window. Question: for these buyers, does reserving some of the 10 slots for assets chosen by a different method improve nDCG@10 over V4?

## What was known when this was written

- The bundled reference scores on the 433 users (Popularity, CBF, Latest buy, Latest buy or sell, original-text TF-IDF, Qwen Encoder) and the team's earlier results on the retired 500-user set.
- From a self-test that computes no score: the development cohort sizes (645, 567 and 397 users); the number of users whose 10 slots are all repeat purchases under V4 (331, 352, 290; 307 of the 433 official users); and that the cohort rule below reproduces the official `users.txt` exactly at 1 September 2021 (only the set equality was printed).
- No development or official score of any candidate below had been computed by anyone, including the AI tools used.

## Candidates (fixed; no others will be added)

Each candidate keeps V4's repeat part (previously bought eligible assets, ordered by a recency-weighted Buy count: each Buy adds 0.5^(age in days / 90); ties by latest Buy, then ISIN), takes at most `cap` of them, and fills the remaining slots from the other eligible assets by one fill method. Ties within a fill, and assets a fill scores zero, follow popularity over the 90 days before the cutoff.

| Cap on repeats | Fill methods |
| --- | --- |
| 10 (V4 when the fill is recentpop), 7, 5 | `recentpop`: popularity over the 90 days before the cutoff (V4's fill) ; `itemcf`: item-based collaborative filtering, cosine similarity of assets over all customers' Buy histories before the cutoff ; `p3`: a three-step random walk on the customer-asset Buy graph (a PageRank-style graph method) ; `tfidf`: the course Encoder's original-text TF-IDF profile, using its own code |

That gives 12 candidates. `weighted+cap10+recentpop` is V4 and the baseline.

## Development cohorts

The official selection rule applied at earlier cutoffs: customers with an as-of profile, an eligible Buy in the three months before the cutoff, and at least 3 distinct eligible Buy ISINs in the 60-day window. Cutoffs 1 March, 1 May and 1 July 2021; all windows end before 1 September 2021. Metric: the starter's nDCG@10, mean over the cohort.

## Selection rule

1. A candidate replaces V4 only if (a) its mean nDCG@10 over the three windows is strictly higher than V4's, and (b) it is strictly higher than V4 in at least two of the three windows.
2. Among qualifying candidates, select the highest three-window mean; on an exact tie, the candidate listed first (higher cap, then the fill order above).
3. If none qualifies, keep V4.
4. The result is final. No candidate, parameter or window is added after development scores are seen.

## Official run and reporting

The selected candidate is run once on the 433 official users, validated and scored with the instructor's evaluator. That is the team's submission. Afterwards, for reporting only and not to change the choice: V4, the selected configuration with the recency weighting removed (plain Buy count) and with recency order only, and the selected cap with the recentpop fill. If Qwen rewrites of the asset descriptions are generated, the Encoder fill is reported as an ablation against the `tfidf` fill at the same cap (its matched no-LLM control); it is not a candidate.
