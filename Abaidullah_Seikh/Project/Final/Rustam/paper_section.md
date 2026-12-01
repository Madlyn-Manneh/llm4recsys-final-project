# Official evaluation of transaction-history representations

## Research question and comparison

Does a Qwen-written summary of the same Buy history change nDCG@10 for a fixed-candidate FAR-Trans reranker? The primary comparison replaces the Buy-history text with its generative summary and keeps the rank prompt, Qwen revision and ordered top-50 CBF pool fixed. The deterministic template preserves counts under the same 120-token summary budget. The supplied Ranker is a recency-aware implementation based on LLMRank. [LLMRank](https://arxiv.org/abs/2305.08845)

The official split uses 500 users and 785 eligible assets. Histories and metadata are strictly before 1 September 2021. Eligible purchases from 1 September inclusive to 31 October exclusive determine binary relevance. The primary mean includes all 500 users and assigns zero to the 429 with no eligible future Buy. The 71-buyer mean is secondary. The candidate lists and prompting settings were fixed before the official scoring.

## Official results

| Method | nDCG@10, all 500 | nDCG@10, 71 buyers | CBF fallbacks |
|---|---:|---:|---:|
| Popularity | 0.0201 | 0.1413 | — |
| CBF (unchanged candidate order) | 0.0351 | 0.2475 | — |
| Latest buy | 0.0642 | 0.4523 | — |
| Latest buy or sell | 0.0619 | 0.4358 | — |
| Supplied Ranker | 0.0337 | 0.2375 | 133 |
| Raw Buy history | 0.0345 | 0.2433 | 2 |
| Qwen summary | 0.0357 | 0.2513 | 1 |
| Deterministic template | 0.0335 | 0.2361 | 1 |
| Structured history (RQ1) | 0.0370 | 0.2606 | 4 |
| Fact-preserving summary (RQ1) | 0.0337 | 0.2373 | 2 |
| Supplied Ranker, shuffled | 0.0278 | 0.1956 | 139 |

The Qwen summary scored 0.0357, above raw history at 0.0345. The template scored 0.0335. The primary paired difference was +0.0011 over all users, with 8 wins, 484 ties and 8 losses. The gain comes from the magnitude of the eight improvements. On the earlier Session 3 development split, raw history scored 0.0304, the Qwen summary 0.0286 and the template 0.0334. The direction changed between evaluation windows.

| Paired comparison | Mean delta, all users | Mean delta, buyers | Wins / ties / losses among buyers |
|---|---:|---:|---:|
| Qwen summary minus raw history | +0.0011 | +0.0080 | 8 / 55 / 8 |
| Template minus raw history | -0.0010 | -0.0072 | 5 / 60 / 6 |
| Qwen summary minus template | +0.0022 | +0.0152 | 8 / 55 / 8 |
| Fact-preserving summary minus structured history | -0.0033 | -0.0233 | 4 / 61 / 6 |
| Shuffled minus original supplied Ranker | -0.0060 | -0.0419 | 2 / 58 / 11 |

For the 341 users with 1–5 eligible pre-cutoff Buy transactions, the descriptive Qwen-minus-raw difference was −0.0006, with one win, 338 ties and two losses.

## Candidate coverage and failure case

The shared top 50 included at least one future purchase for **35 of 71 buyers**. The other 36 buyers have zero attainable gain at this candidate stage. The oracle nDCG@10 for the fixed pool is 0.0595. Latest buy reaches 0.0642 using the full eligible universe.

In one case, the only future purchase was present in the candidates. Raw history ranked it third and the summary moved it out of the top ten. Both rankings passed validation. The supplied Ranker used its CBF fallback for this case.

| Method | Hit rank(s) in top 10 | nDCG@10 |
|---|---|---:|
| CBF (unchanged candidate order) | 2 | 0.6309 |
| Raw Buy history | 3 | 0.5000 |
| Qwen summary | — | 0.0000 |
| Deterministic template | 3 | 0.5000 |
| Supplied Ranker | 2 | 0.6309 |

The Qwen summaries repeated 202 of 1,802 visible ISINs across users. The fact-preserving prompt retained 1,029 and reached its 120-token cap for 128 users. The original Qwen prompt reached the cap for five users. The string audit measures literal ISIN retention.

For the 309 users with valid results in both supplied-Ranker conditions, the first asset shown ranked first in 150 original-order runs and 34 shuffled runs. In the shuffled condition, 110 users still received the original CBF leader at rank one. Mean nDCG@10 fell by 0.0060 under the seed-0 permutation of the same candidate pool.

## Reproduction and scope

Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` ran on four H100s using float32, greedy decoding, thinking disabled, batch size 8 and an 8,192-token context limit. The supplied Ranker used the course prompt, parser and 512-token cap in the batched float32 run. The instructor's archived Ranker score is 0.0350. All four classical scores matched the distributed reference at full precision. Each invalid ranking uses the original CBF top ten. The official evaluator independently validated the raw-history CSV and the same format checks passed for every other ranker.

Raw-history ranking took 63.7 s. The Qwen summary plus ranking stages took 213.7 s. These wall times include tokenization and output logging. Model load is recorded separately. The comparison covers warm users, this candidate generator and one pinned LLM. The outcome is observed purchase behavior.

Rustam froze the course inputs, executed the official Ranker and RQ2 conditions, produced the shared GPU rankings for RQ1, and checked the metrics and failure cases.

Full-precision results and provenance are in [official_summary.json](experiment/results/official_summary.json). The reproduction steps are in [README.md](README.md).
