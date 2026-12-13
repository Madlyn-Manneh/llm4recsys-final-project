# FAR-Trans reranking on the official 433-user cohort

All conditions use the ordered top-50 CBF lists from the course starter with `PYTHONHASHSEED=0`. Qwen3-1.7B used float32, greedy decoding and thinking disabled. All nine GPU ranking files passed the instructor’s evaluator. This cohort comprises 433 users who bought at least three distinct eligible assets in the evaluation window. The 500-user study used a different cohort.

| Method | nDCG@10 | Fallbacks | Parse repairs | Context limit |
|---|---:|---:|---:|---:|
| Frozen CBF order | 0.192016 | — | — | — |
| Raw history | 0.191813 | 6 | 0 | 0 |
| Qwen summary | 0.178460 | 2 | 1 | 0 |
| Deterministic template | 0.187853 | 2 | 0 | 0 |
| Structured history | 0.189594 | 2 | 0 | 0 |
| Fact-preserving Qwen summary | 0.189960 | 1 | 4 | 0 |
| Own risk profile (D) | 0.173896 | 1 | 0 | 0 |
| Shuffled risk profile (E) | 0.166459 | 0 | 0 | 0 |
| Supplied Ranker | 0.198651 | 373 | 0 | 74 |
| Supplied Ranker, shuffled | 0.180596 | 378 | 0 | 74 |

| First minus second | Mean nDCG@10 delta | Better / same / worse | Identical ordered top 10 |
|---|---:|---:|---:|
| Qwen summary minus Raw history | -0.013353 | 69 / 277 / 87 | 92 |
| Deterministic template minus Raw history | -0.003960 | 49 / 321 / 63 | 152 |
| Fact-preserving Qwen summary minus Structured history | +0.000366 | 74 / 291 / 68 | 158 |
| Own risk profile (D) minus Qwen summary | -0.004564 | 64 / 300 / 69 | 146 |
| Shuffled risk profile (E) minus Own risk profile (D) | -0.007438 | 43 / 334 / 56 | 228 |
| Supplied Ranker, shuffled minus Supplied Ranker | -0.018055 | 17 / 383 / 33 | 351 |

Replacing raw history with the Qwen summary lowered mean nDCG@10 by 0.013353. The deterministic template also scored below raw history. The fact-preserving summary and structured history had a mean difference of +0.000366. Adding the user's own profile reduced the mean by 0.004564 in this cohort. The supplied Ranker fell back to CBF for 373 of 433 users, including 74 context-limit cases.

The top 50 include at least one future purchase for 289 of 433 users. The remaining 144 receive zero gain from any ordering of those candidates. The oracle for the frozen pool is 0.359788. At least one novel purchase was reachable for 57 of 316 users with novel purchases.

The distributed CBF reference is 0.191892. The unchanged order of our frozen candidates scores 0.192016 and is the matched control for reranking. The two CBF top-10 lists differ for 12 of the 433 users. Nine have the same assets in a different order, and three have different assets in the top ten.

| Inference stage | Wall time (s) |
|---|---:|
| structured_history | 138.0 |
| fact_preserving_summary_generation | 173.0 |
| fact_preserving_summary | 119.4 |
| raw_history | 148.0 |
| qwen_summary_generation | 161.2 |
| qwen_summary | 119.8 |
| template_summary_generation | 0.9 |
| template_summary | 117.2 |
| d_profile_generation | 175.9 |
| d_profile | 120.4 |
| e_shuffled_profile_generation | 170.9 |
| e_shuffled_profile | 120.2 |
| course_ranker | 709.9 |
| course_ranker_shuffled | 710.0 |

The run used one H100. Stage wall time includes batching, generation and logging. The aggregate JSON records source hashes, fallback counts, timings and the SHA‑256 values of the evaluated CSVs.

## Encoder preparation and cost

The course Encoder paraphrases the original asset descriptions available before each cutoff. We used Qwen3-1.7B at revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` with greedy float32 generation, thinking disabled, batch size 32 and a 160-token limit. Identical source descriptions share one generation. The three development cutoffs used 709 unique generations in 30.8 seconds on one H100. The 1 September 2021 cutoff had 785 eligible assets and used 719 unique generations in 32.0 seconds on one H100, with zero fallbacks. These are one-off generation times, excluding model loading. The asset text can be reused across customers.

Rustam used OpenAI Codex Desktop with `gpt-6.2-sol` to implement, run and verify the experiments. The logged CLI versions were `0.169.0-alpha.11.1` for the earlier 500-user runs and `0.174.0-alpha.17` for the 433-user runs.
