# Team 8: FAR-Trans final project (LLM4Rec, HSE, FKN)

Team members: Abaidullah Seikh (Dastan), Madlyn Manneh, Rustam Shangareev. Each member's work is in their own folder.

**Submitted method: `team8_v4`**, a recency-weighted refinement of Latest buy. On the official FKN evaluation set it scores nDCG@10 = 0.06701449815266278 over all 500 users (Latest buy: 0.06422460274011026). It uses no LLM and no training.

The LLM reranking experiments (RQ1, RQ2, RQ4) are comparisons reported in the paper, not the submitted method.

Exact commit of the submission: the commit given in the team's hand-in.

## 1. Reproduce the submitted predictions

Requirements:

- Python 3.10 or newer, standard library only. Tested with Python 3.12.10 on Windows 11 and Python 3.13 on Linux, with identical output.
- The instructor's package `FAR_Trans_FKN_Final` (starter, evaluator, `users.txt`, `protocol.json`).
- The FAR-Trans dataset from <https://researchdata.gla.ac.uk/1658/>: the folder that holds `transactions.csv`, `asset_information.csv`, `customer_information.csv` and `close_prices.csv`. The evaluator refuses files whose SHA-256 differs from `protocol.json`.

Commands, from the repository root (replace the two paths):

```bash
python Madlyn_Manneh/session4/bench_variants.py official \
  --package-dir /path/to/FAR_Trans_FKN_Final --data-dir /path/to/FAR-Trans \
  --users-file /path/to/FAR_Trans_FKN_Final/users.txt --variant V4 --out-dir outputs/team8_v4

cd /path/to/FAR_Trans_FKN_Final
python fkn_final_evaluate.py --data-dir /path/to/FAR-Trans \
  --predictions /path/to/repo/outputs/team8_v4/predictions.csv
```

Expected results:

| Item | Value |
| --- | --- |
| Rows | 5,000 (500 users x 10 distinct eligible ISINs), header `method,user_id,rank,ISIN`, method `team8_v4` |
| `predictions.csv` SHA-256 | `938c91cbbbae73e106cc9c53a2967962f03098ce1c32ab4b530cf0524b812141` |
| nDCG@10, all 500 users | 0.06701449815266278 |
| nDCG@10, 71 users with eligible purchases | 0.47193308558213226 |
| Protocol SHA-256 reported by the evaluator | `350165674ae34fbc8cad25051ee86eeae5930690bd96b4f6c65b6ef0af8e629d` |

Recorded outputs: `Madlyn_Manneh/session4/official_run.json` and `Madlyn_Manneh/session4/official_eval.json`. `predictions.csv` itself is not committed because it contains customer IDs.

## 2. The method and its settings

`bench_variants.py` (SHA-256 `0aee1cbb83aea4cf6ccb01d3d6e5fda67a71ebc7b242b74e204c816df5df0c66`) builds each user's list from Buy events strictly before the cutoff, under the starter's row policy (exact duplicate rows removed, negative transaction IDs excluded, eligible assets only):

1. Previously bought eligible assets, ordered by a recency-weighted Buy count: each Buy adds 0.5^(age in days / 90). Ties go to the more recent Buy, then to ISIN order.
2. Remaining slots are filled by popularity over the 90 days before the cutoff (distinct buyers), with ties broken by all-time popularity, then ISIN.

Fixed settings: 90-day half-life, 90-day popularity window, 10 items per user. Nothing is trained or tuned on the official labels.

Fallback policy: none is needed. Every user receives 10 distinct eligible assets. Invalid outputs: 0. Fallbacks: 0.

## 3. How V4 was chosen

The five candidates (V0 = Latest buy, V1 to V4) and the selection rule are in `Madlyn_Manneh/session4/BENCH_RULE.md` (SHA-256 `483b77a6d243e63d271f59a74be5c29d81008136febe2da96be1649a716ff432`). The rule was committed in `de2d566` before any development score was computed. The development results followed in `1a88254`.

Development windows: the official users at cutoffs 2021-03-01, 2021-05-01 and 2021-07-01, each with 60 days of labels, all ending before the official cutoff. To repeat the selection:

```bash
python Madlyn_Manneh/session4/bench_variants.py selftest --package-dir /path/to/FAR_Trans_FKN_Final \
  --data-dir /path/to/FAR-Trans --users-file /path/to/FAR_Trans_FKN_Final/users.txt
python Madlyn_Manneh/session4/bench_variants.py dev --package-dir /path/to/FAR_Trans_FKN_Final \
  --data-dir /path/to/FAR-Trans --users-file /path/to/FAR_Trans_FKN_Final/users.txt \
  --rule-file Madlyn_Manneh/session4/BENCH_RULE.md --out-dir outputs/dev
```

The `dev` command prints `SELECTED: V4`; the full results are in `Madlyn_Manneh/session4/dev/dev_results.json`.

## 4. Timing

| Stage | Time |
| --- | --- |
| Training | 0 s (none) |
| End-to-end generation (data loading, ranking, writing `predictions.csv`) | 7.97 s on an AMD Ryzen 5 7430U laptop, Windows 11, Python 3.12.10 |
| Preprocessing and caching | None: every run reads the four CSV files from scratch |

## 5. LLM comparisons (not submitted)

Model: Qwen/Qwen3-1.7B, revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. Settings: float32, TF32 off, greedy decoding, thinking disabled, seed 0, batch size 8, at most 120 summary tokens and 60 ranking tokens (512 for the supplied Ranker). Run on 4 x NVIDIA H100 80GB with torch 2.9.1+cu128, transformers 4.57.6 and Python 3.11.5.

All arms rerank the same frozen 50 CBF candidates per user. An output that cannot be parsed into 10 distinct candidates falls back to the CBF top 10.

| Arm | nDCG@10, all 500 | Fallbacks | Parse repairs | Context-limit errors | Owner |
| --- | ---: | ---: | ---: | ---: | --- |
| Structured history (RQ1) | 0.0370 | 4 | 1 | 0 | Dastan; run by Rustam |
| Summary + own profile, D (RQ4) | 0.0364 | 1 | 0 | 0 | Madlyn; run by Rustam |
| Qwen summary (RQ2; RQ4 arm C) | 0.0357 | 1 | 2 | 0 | Rustam |
| Raw history (RQ2; RQ4 arm B) | 0.0345 | 2 | 0 | 0 | Rustam |
| Supplied Ranker | 0.0337 | 133 | 0 | 7 | Rustam |
| Fact-preserving summary (RQ1) | 0.0337 | 2 | 7 | 0 | Dastan; run by Rustam |
| Summary + shuffled profile, E (RQ4) | 0.0336 | 3 | 0 | 0 | Madlyn; run by Rustam |
| Template summary (RQ2) | 0.0335 | 1 | 0 | 0 | Rustam |
| Supplied Ranker, shuffled presentation | 0.0278 | 139 | 0 | 7 | Rustam |
| CBF order (matched control) | 0.0351 | - | - | - | starter |

The instructor's reference score for the supplied Ranker is 0.0350.

Reproduction commands for the GPU runs: see `Rustam_Shangareev/session4/README.md` (commits `9704f1d`, `d6f4f05`). From the repository root:

```bash
python Rustam_Shangareev/session4/reproduce.py \
  --course-archive /path/to/FAR_Trans_FKN_Final.zip --data-dir /path/to/FAR-Trans \
  --model-dir /path/to/Qwen3-1.7B-70d244cc --output-dir /tmp/team8-official-replay
```

It needs four GPUs (CUDA 12.8, torch 2.9.1, transformers 4.57.6); `--prepare-only` verifies the inputs and freezes the candidate pool without a GPU. Results: `Rustam_Shangareev/session4/official_summary.json` and `rq4_official_summary.json`.

Repeat-first comparisons on these rankings (B1 0.0608, C+R-all 0.0594): `Abaidullah_Seikh/Project/Final` (commit `0d19f57`). The plan is in `PLAN_OFFICIAL_COMPARISON.md`; run `python Abaidullah_Seikh/Project/Final/scripts/official_repeat_first.py gates`, then the same command with `finish`. Results: `Abaidullah_Seikh/Project/Final/results/official_comparison.json`. These rankings passed the starter's format check but were not run through the instructor's evaluator.

Independent checks: the nine GPU ranking files in the table above were re-scored with the instructor's evaluator, with matching scores and flag counts (`Madlyn_Manneh/session4/checks/`, commit `15e43fe`). The V4 versus Latest buy paired counts are in `Madlyn_Manneh/session4/checks/v4_vs_latest_buy.json` (commit `e48b947`).

## 6. Data and privacy

No credentials are stored in this repository. The submitted `predictions.csv` and the GPU ranking files are kept out of the repository. `Abaidullah_Seikh/Project/Final/outputs/` does contain per-user prediction, context and response files with the pseudonymous customer IDs of the public FAR-Trans dataset; the FAR-Trans CSV files themselves are also in the repository.

## 7. Repository map

| Folder | Contents |
| --- | --- |
| `Abaidullah_Seikh/Project/` | Dastan: Sessions 1 to 3, RQ1 (structured vs fact-preserving summaries, repeat-first rules); `Final/`: official repeat-first comparison |
| `Madlyn_Manneh/` | Madlyn: Sessions 1 to 3, RQ4 (profile fields in the summary); `session4/`: submitted method, selection rule, checks |
| `paper/` | The team paper (`team8_paper.md`) |
| `Rustam_Shangareev/` | Rustam: Sessions 2 and 3, RQ2 (raw vs summary vs template); `session4/`: official GPU runs for RQ1, RQ2, RQ4 and the supplied Ranker |
