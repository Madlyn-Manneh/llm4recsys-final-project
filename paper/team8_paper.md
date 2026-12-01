---
title: "History text matters little: LLM reranking versus repeat-aware recency on FAR-Trans"
author: "Team 8: Abaidullah Seikh (Dastan), Madlyn Manneh, Rustam Shangareev"
date: "LLM4Rec, HSE FKN, December 2026"
---

## 1. Question and findings

The team question is whether *how* the purchase history is shown to an LLM reranker changes nDCG@10 on FAR-Trans, or whether candidate coverage and repeat purchases decide the outcome instead. Three research questions answer it, one per member.

- **RQ1 (Dastan):** does a fact-preserving LLM summary of the Buy history beat structured features of the same facts? No: the fact-preserving summary scores 0.0337, below the structured arm at 0.0370, and once a repeat-first rule is applied the representation matters little (B1 and C+R-all differ by 0.0014).
- **RQ2 (Rustam):** does a Qwen-written summary of the same history change nDCG@10 versus the raw history? The summary-minus-raw difference changes the score for 16 buyers, 8 better and 8 worse, so it shows no consistent direction.
- **RQ4 (Madlyn):** does adding risk level and investment capacity to the summary help? D (summary + profile) is +0.0007 above C (summary), changing the score for only 16 users, and the shuffled-profile ablation E is −0.0028 below D; on development D was below C, so the profile fields give no consistent gain.

The main finding is that no history representation reliably changes ranking, while a repeat-aware recency method does: the submitted method `team8_v4` scores 0.0670 over all 500 users, above Latest buy at 0.0642, and the best any reranker of the fixed 50-candidate pool can reach is 0.0595.

## 2. Closest prior work

LLMRank shows that large language models can rank recommendation candidates zero-shot and that their output carries position bias [1]. FAR-Trans is the public financial asset recommendation dataset from a European bank, with transactions, prices and customer profiles such as risk level and investment capacity [2]. Neither work answers whether the *text* of a transaction-history representation, versus repeats and coverage, decides ranking for this task.

## 3. Protocol

The official split uses 500 users and 785 eligible assets. Histories and metadata are strictly before 1 September 2021; eligible purchases from 1 September inclusive to 31 October exclusive determine binary relevance. The primary metric is mean nDCG@10 over all 500 users, with the 429 users who buy nothing counted as zero; the 71-buyer mean is secondary. Every LLM arm reranks the same ordered top-50 CBF candidate pool with fixed prompting settings, and the unchanged candidate order is the matched control. An output that cannot be parsed into 10 distinct candidates falls back to the CBF top 10. No significance test is reported; paired differences are reported as better/same/worse counts.

## 4. Official results

| Method | nDCG@10, all 500 | nDCG@10, 71 buyers | CBF fallbacks |
|------------------------------|---:|---:|---:|
| team8_v4 (submitted) | 0.0670 | 0.4719 | 0 |
| Latest buy | 0.0642 | 0.4523 | — |
| Latest buy or sell | 0.0619 | 0.4358 | — |
| B1 (A+R-all, RQ1) | 0.0608 | 0.4285 | — |
| C+R-all (RQ1) | 0.0594 | 0.4183 | — |
| A+R (RQ1) | 0.0416 | 0.2927 | — |
| C+R (RQ1) | 0.0400 | 0.2814 | — |
| A: structured (RQ1) | 0.0370 | 0.2606 | 4 |
| D: summary + profile (RQ4) | 0.0364 | 0.2565 | 1 |
| Qwen summary (RQ2; RQ4 arm C) | 0.0357 | 0.2513 | 1 |
| CBF (matched control) | 0.0351 | 0.2475 | — |
| Raw Buy history (RQ2; RQ4 arm B) | 0.0345 | 0.2433 | 2 |
| Supplied Ranker | 0.0337 | 0.2375 | 133 |
| C: fact-preserving (RQ1) | 0.0337 | 0.2373 | 2 |
| E: shuffled profile (RQ4) | 0.0336 | 0.2367 | 3 |
| Deterministic template (RQ2) | 0.0335 | 0.2361 | 1 |
| Supplied Ranker, shuffled | 0.0278 | 0.1956 | 139 |
| Popularity | 0.0201 | 0.1413 | — |

The instructor's reference score for the supplied Ranker is 0.0350, higher than our own 0.0337 run, which used the course prompt, parser and 512-token cap and fell back on 133 users.

## 5. RQ1: structured history, a fact-preserving summary, and a repeat-first rule (Dastan)

For sparse-history users, does a fact-preserving LLM summary of the Buy history improve nDCG@10 over structured features of the same facts? Arm A (structured) lists Buy counts per ISIN, the assets bought more than once and the attribute shares, without an LLM; arm C (fact-preserving summary) replaces that block with a Qwen summary written to name every ISIN with its count and to state the repeats. C costs a second model call per user.

The repeat-first rule moves assets the user bought before the cutoff to the top, ordered by Buy count with ties broken by recency, then model order, then CBF order; the +R variants apply it within the 50 candidates, and the -all variants may promote any previously bought eligible asset. B1 (A+R-all) was selected on development users 301–400 before the official set was released.

On the official set C scores 0.0337, below A at 0.0370 (−0.0033), and C and A showed no consistent difference on development. Once the rule is applied the representation matters little: B1 and C+R-all differ by 0.0014. The rule improved both arms, and the variant over all eligible assets gave the largest gain. B1 came close to Latest buy for individual buyers (20 better, 18 worse) but scored lower on average, consistent with development users 201–400; it is reported as a comparison, not the submitted method.

## 6. RQ2: raw history versus a Qwen summary versus a deterministic template (Rustam)

Does a Qwen-written summary of the same Buy history change nDCG@10 for a fixed-candidate reranker? The primary comparison replaces the Buy-history text with its generative summary and keeps the rank prompt, Qwen revision and ordered top-50 CBF pool fixed. The deterministic template preserves counts under the same 120-token summary budget.

The Qwen summary scored 0.0357, above raw history at 0.0345; the template scored 0.0335. The primary paired difference was +0.0011 over all users, with 8 better, 484 same and 8 worse; among the 71 buyers the mean delta was +0.0080 with 8 better, 55 same and 8 worse. The summary-minus-raw difference changes the score for 16 buyers, 8 better and 8 worse, so it shows no consistent direction. The template-minus-raw difference was −0.0010 over all users (5 better, 60 same, 6 worse among the 71 buyers). On the earlier Session 3 development split the direction changed: raw history 0.0304, the Qwen summary 0.0286 and the template 0.0334. For the 341 users with 1–5 eligible pre-cutoff Buys, the descriptive Qwen-minus-raw difference was −0.0006 (1 better, 338 same, 2 worse). The Qwen summaries kept 202 of 1,802 visible ISINs across users; the fact-preserving prompt retained 1,029 and reached its 120-token cap for 128 users.

## 7. RQ4: profile fields in the summary (Madlyn)

RQ4 asks whether adding a customer's risk level and investment capacity to the LLM summary changes nDCG@10 versus the summary alone. Five arms are compared: B (raw history) and C (summary) are the shared team arms, D adds the user's own risk level and investment capacity to the summary, E replaces D's profile with another user's under a seed-0 shuffle, and the CBF order is the matched control. Arms D and E were designed and scripted by Madlyn and executed by Rustam on his GPU at her request.

On the official set D scores 0.0364 and C 0.0357, so D−C is +0.0007 (9 better, 484 same, 7 worse; 152 identical ordered top-10 lists), and E scores 0.0336, so E−D is −0.0028 (4 better, 491 same, 5 worse; 274 identical lists). Among the 71 buyers the deltas are larger: D−C +0.0052 (9/55/7) and E−D −0.0198 (4/62/5). These differences rest on a handful of users, so no improvement is claimed. For contrast, on the earlier 200-user development sample D (0.0264) sat below C (0.0286) and E (0.0258) below D. The summary hit the 120-token cap 79 times for D and 82 for E; 56 users had no profile available at the cutoff, and 444 profiles were permuted in E.

## 8. Coverage, position and a failure case

Candidate coverage bounds every LLM arm. The shared top 50 included at least one future purchase for 35 of the 71 buyers, so the other 36 buyers have zero attainable gain; the oracle nDCG@10 for the fixed pool is 0.0595. Repeats are the main lever: 48 of the 71 buyers bought again an asset they had bought before the cutoff (107 user–asset pairs), but only 40 of those pairs were in the user's 50 candidates, so a rule confined to the pool (A+R) gained far less than one over all eligible assets. Latest buy (0.0642) and B1 (0.0608) can exceed this ceiling because they rank assets outside the 50 candidates.

In one failure case the only future purchase was present in the candidates: the CBF order ranked it second (0.6309), raw history third (0.5000), and the Qwen summary moved it out of the top ten entirely (0.0000), while the deterministic template kept it third. Every output was valid. The supplied Ranker also shows position sensitivity: for the 309 users with valid results in both conditions, the first-shown asset ranked first in 150 original-order runs but only 34 shuffled runs, and mean nDCG@10 fell by 0.0060 under a seed-0 permutation.

## 9. Submitted method: team8_v4 (Madlyn)

The submitted method `team8_v4` is a recency-weighted refinement of Latest buy that uses no LLM and no training. It orders previously bought eligible assets by a recency-weighted Buy count where each Buy adds 0.5^(age in days / 90), breaks ties by the more recent Buy then ISIN, and fills the remaining slots by popularity over the 90 days before the cutoff. Five candidates (V0 = Latest buy through V4) and the selection rule were fixed in `BENCH_RULE.md` and committed in `de2d566` before any development score was computed. The rule requires a variant to beat V0 on the three-window mean and in at least two of three development windows; only V1 and V4 qualified, and V4 was selected on the higher mean (0.1219 versus V0's 0.1210). The development gain is small (+0.0009), and V4 scored below V0 in the March window. The exact submission commit is the one listed in our hand-in.

On the official set V4 scores 0.0670 over all 500 users and 0.4719 over the 71 buyers. Against Latest buy it is better for 19 buyers, the same for 43 and worse for 9, with only 2 of 500 users receiving an identical top-10 list, and a mean delta of +0.0028 over all users. Generation (data loading, ranking and writing) took 7.97 s with 0 s training.

## 10. Limitations

The results are one model size, one candidate generator and one pinned Qwen revision. Only 71 of 500 users have any eligible future purchase, and each paired LLM difference rests on a handful of users, so no significance test is reported. Nine of the GPU ranking files were validated by the official evaluator; the four repeat-first variants (A+R, C+R, B1, C+R-all) passed only the starter's format check. Coverage caps every reranker at 0.0595, so LLM arms cannot exceed it, and the repeat-aware methods that do exceed it rank outside the 50-candidate pool. V4's margin over Latest buy is small (19 buyers better, 9 worse), and the defence sample may change. 300 official users also appear in the Session 3 development sets, which used a June 2021 cutoff and a 30-day window, so no official label was used in development. The outcome is observed purchase behaviour, not profit or suitability, and no causal claim is made.

## 11. Reproducibility, contributions and AI tools

Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` ran on four H100s using float32, greedy decoding, thinking disabled, batch size 8 and an 8,192-token context limit, with a 120-token summary cap and a 60-token ranking cap. The supplied Ranker used the course prompt, parser and 512-token cap. All four classical scores matched the distributed reference at full precision. Full-precision results and provenance are in each member's folder; the repository README gives the command, expected hash and score for the submitted `predictions.csv`.

**Dastan** designed RQ1 (structured arm A, the fact-preserving summary instruction for C), the repeat-first rule and its variants, selected B1 on development users 301–400, ran the RQ1 development experiments, rebuilt the official protocol, and scored the repeat-first comparison on the official rankings. Evidence: `Abaidullah_Seikh/Project/Session 3` (commit `728aac8`) and `Abaidullah_Seikh/Project/Final` (commit `0d19f57`).

**Madlyn** designed and scripted RQ4 arms D and E, ran the Session 2 and Session 3 RQ4 experiments, and built the submitted method: `bench_variants.py` and `BENCH_RULE.md` (commit `de2d566`), the development selection and official run (`dev/dev_results.json`, `official_run.json`, `official_eval.json`, commit `1a88254`), the independent evaluator re-scoring (`checks/`, commit `15e43fe`), the V4 versus Latest buy comparison (`checks/v4_vs_latest_buy.json`, commit `e48b947`), and the README (commit `d3d75b5`).

**Rustam** froze the course inputs, executed the official Ranker and RQ2 conditions, produced the shared GPU rankings for RQ1, ran Madlyn's arms D and E, and checked the metrics and failure cases. Evidence: `Rustam_Shangareev/session4` (commits `9704f1d`, `d6f4f05`).

AI tools:

AI tools: Madlyn used opencode v2.0.27 (running DeepSeek V4 Pro) to create files, run commands and commit. Rustam used OpenAI Codex Desktop (CLI 0.169.0-alpha.11.1, model gpt-6.2-sol) to implement, run and verify the official experiments. Dastan opencode openAI GPT 6.1 sol

## References

[1] Y. Hou, J. Zhang, Z. Lin, H. Lu, R. Xie, J. McAuley, W. X. Zhao. Large Language Models are Zero-Shot Rankers for Recommender Systems. ECIR 2024. <https://arxiv.org/abs/2305.08845>

[2] J. Sanz-Cruzado, N. Droukas, R. McCreadie. FAR-Trans: An Investment Dataset for Financial Asset Recommendation. 2024. <https://arxiv.org/abs/2407.08692>. Dataset: <https://doi.org/10.5525/gla.researchdata.1658>
