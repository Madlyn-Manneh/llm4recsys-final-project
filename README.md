# Team 8: FAR-Trans final project (LLM4Rec, HSE, FKN)

Team members: Abaidullah Seikh (Dastan), Madlyn Manneh, Rustam Shangareev. Each member's work is in their own folder.

**Submitted method: `team8_llm`**, an LLM-based variant of our non-LLM baseline `team8_final`. On the official FKN evaluation set (433 users, package `FAR_Trans_GSB_FKN_Final_433_v2`) it scores nDCG@10 = **0.5177207640526549**. The baseline `team8_final` scores 0.5288839504570247 and Latest buy 0.5017324973355878.

Following the lecturer's clarification of 13 December 2026, the LLM is a design constraint: we submit the LLM-based variant that scored best on development, chosen by a rule committed before any score (`Madlyn_Manneh/final_session/llm/LLM_SELECTION_RULE.md`, commit `b43afa0`). The non-LLM baseline is kept for comparison. It scores higher, and the paper reports this as a negative result.

Exact commit of the submission: the commit given in the team's hand-in.

## 1. Reproduce the submitted predictions

Requirements:

- Python 3.10 or newer, standard library only. No GPU, model or training is needed to rank, because the Qwen rewrites are cached in the repository (section 2).
- The instructor's package `FAR_Trans_GSB_FKN_Final_433_v2` (starter, evaluator, `users.txt`, `protocol.json`).
- The FAR-Trans dataset from <https://researchdata.gla.ac.uk/1658/>: the folder that holds `transactions.csv`, `asset_information.csv`, `customer_information.csv` and `close_prices.csv`. The evaluator refuses files whose SHA-256 differs from `protocol.json`.

Commands, from the repository root (replace the two paths; on Windows PowerShell set `$env:PYTHONHASHSEED = "0"` instead of the prefix):

```bash
PYTHONHASHSEED=0 python -B Madlyn_Manneh/final_session/llm/team8_llm.py \
  --package-dir /path/to/FAR_Trans_GSB_FKN_Final_433_v2 --data-dir /path/to/FAR-Trans \
  --fill-dir Madlyn_Manneh/final_session \
  --rewrites-dir Madlyn_Manneh/final_session/llm/rewrites/2021-09-01 \
  --out-dir outputs/team8_llm

cd /path/to/FAR_Trans_GSB_FKN_Final_433_v2
python fkn_final_evaluate.py --data-dir /path/to/FAR-Trans \
  --predictions /path/to/repo/outputs/team8_llm/predictions.csv
```

Expected results:

| Item | Value |
| --- | --- |
| Rows | 4,330 (433 users x 10 distinct eligible ISINs), header `method,user_id,rank,ISIN`, method `team8_llm` |
| `predictions.csv` SHA-256 | `80e7f3cbb1ea3d0ac87c11538a27352f2e340c8fd604db8ac0f1cbb362e4aba6` |
| nDCG@10, all 433 users | 0.5177207640526549 |
| Protocol SHA-256 reported by the evaluator | `6bd2b7ef52c4e213f82537c73247e8d920ffcaa8430bff7153015ec23ea764a9` |

Recorded outputs: `Madlyn_Manneh/final_session/llm/team8_llm_run.json` (this command) and `Madlyn_Manneh/final_session/llm/llm_submission_run.json` (the selection run, which wrote the same file). `predictions.csv` itself is not committed because it contains customer IDs.

## 2. The method and its settings

`team8_llm.py` builds each user's list from data strictly before 1 September 2021, under the starter's row policy (exact duplicate rows removed, negative transaction IDs excluded, eligible assets only):

1. **Repeat prefix (no LLM).** Previously bought eligible assets, ordered by a recency-weighted Buy count: each Buy adds 0.5^(age in days / 90). Ties go to the more recent Buy, then to ISIN order. At most 10 assets. This is the same prefix as `team8_final`.
2. **Fill (LLM).** Remaining places are ranked by the course Encoder (`far_trans_llm_baselines/encoder.py`): a buy-count-weighted TF-IDF profile over the original asset descriptions combined (`combine_views`) with their Qwen paraphrases. Ties go to Buy popularity in the 90 days before the cutoff. 307 of the 433 users have 10 or more past assets, so the fill matters for 126 users.

LLM settings for the paraphrases: `Qwen/Qwen3-1.7B` (1.7 billion parameters, below the 8-billion limit), revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`, the course Encoder's official prompt, float32, TF32 off, greedy decoding, thinking disabled, batch size 32, at most 160 new tokens. They were generated on one NVIDIA H100 80GB (Python 3.11.5, torch 2.9.1+cu128, transformers 4.57.6, SDPA attention). Notebook: `Rustam_Shangareev/final433/encoder_defence433_official.ipynb`; records: `encoder_official_metrics.json` and `encoder_dev_metrics.json` in the same folder.

Cached rewrites: `Madlyn_Manneh/final_session/llm/rewrites/<cutoff>/` holds `original_text.json` and `generated_text.json` for the three development cutoffs and the official cutoff. They map ISINs to asset text and contain no customer data. `team8_llm.py` refuses to run if the original texts differ from the starter's descriptions of the eligible assets.

Fallback policy: a rewrite that is empty or longer than 40 words is replaced by the original description (the course Encoder's rule). Invalid rewrites at 2021-09-01: 0 of 719 unique calls. Ranking needs no fallback: every user receives 10 distinct eligible assets. Invalid outputs: 0. Fallbacks: 0.

## 3. How `team8_llm` was chosen

The rule (`LLM_SELECTION_RULE.md`, commit `b43afa0`) was committed before any score of the LLM variants, except the development mean of the Encoder fill, which an earlier report had shown. It selects, among four LLM-based variants, the one with the highest mean nDCG@10 over three development cutoffs (2021-03-01, 2021-05-01, 2021-07-01; 60-day windows ending before the official cutoff; 645, 567 and 397 users selected by the official rule). Knowledge rewrites were excluded, because the model's pretraining knowledge postdates every cutoff.

| Eligible variant | Development mean |
| --- | ---: |
| **Encoder fill (`team8_llm`)** | **0.547523** |
| Rerank of the baseline's top 20, structured history | 0.528220 |
| Rerank of the baseline's top 20, raw history | 0.519565 |
| Encoder alone | 0.441726 |
| Baseline `team8_final` (not eligible, no LLM) | 0.560115 |

Results for all variants, with official scores and paired counts: `Madlyn_Manneh/final_session/llm/llm_summary.json` (commit `1f39c84`), produced by `llm/team8_explore.py`. Re-running that selection needs Rustam's private top-20 rerank files, which contain customer IDs and are not in the repository.

## 4. Timing

| Stage | Time |
| --- | --- |
| Training | 0 s (none) |
| End-to-end generation with cached rewrites (data loading, ranking, writing `predictions.csv`) | 8.51 s on an AMD Ryzen 5 7430U laptop, Windows 11, Python 3.12.10 |
| One-off rewrite generation for 2021-09-01 | 32.0 s on one H100 for 719 unique descriptions, plus 4.2 s model loading |
| Preprocessing and caching | The rewrites are generated once per cutoff and cached; they do not depend on any user. Everything else is read from the four CSV files on every run. |

## 5. The non-LLM baseline `team8_final`

Same prefix, with the fill ranked by item-item collaborative filtering instead of the Encoder. Chosen on the same development cutoffs by `Madlyn_Manneh/final_session/FILL_RULE.md` (committed in `afca249` before any development score; results in `aec0121`).

```bash
PYTHONHASHSEED=0 python -B Madlyn_Manneh/final_session/team8_fill.py official \
  --package-dir /path/to/FAR_Trans_GSB_FKN_Final_433_v2 --data-dir /path/to/FAR-Trans \
  --prefix weighted --cap 10 --fill itemcf --method team8_final --out-dir outputs/team8_final
```

Expected: `predictions.csv` SHA-256 `e8beba1bde9511b11ff4368f9d75cd7d1ee995e9c419b0ac7882ca6dff9578d6`, nDCG@10 0.5288839504570247, 6.8 s end to end. Records: `official_run.json`, `official_eval.json`. Ablations of the prefix weighting and the fill: `report/report_summary_final.json` (commits `b272cb4`, `c5fca49`).

## 6. Other LLM comparisons in the paper

- Reading the customer's history (raw, summaries, structured, risk profiles, supplied Ranker) on the starter's 50 CBF candidates: `Rustam_Shangareev/final433/` (`official_433_metrics.json`, `reranking_section.md`; commits `ba32fed`, `9d8a7f5`).
- Repeat-first rule on those rankings and its CBF control: `Abaidullah_Seikh/Project/Final433/` (`results/official_433.json`; commits `d3115cc`, `e552880`).
- Failure-case figures: `Madlyn_Manneh/final_session/llm/paper_checks.json` (commit `1f39c84`).
- Bootstrap intervals, repeat-versus-new breakdown and rerank decomposition: `Madlyn_Manneh/final_session/llm/paper_extra.json`, from `paper_extra.py` (10,000 user-level resamples, seed 0).

All official numbers were produced by the instructor's evaluator on files with 4,330 rows.

## 7. Data and privacy

No credentials are stored in this repository, and no tracked file contains FAR-Trans customer IDs. The submitted `predictions.csv`, the GPU ranking files and all per-user outputs are kept out of the repository, and the two FAR-Trans files with customer data (`customer_information.csv`, `transactions.csv`) are not tracked. Per-user files from earlier sessions were removed from tracking on 13 December 2026 (commit `b0cf205` and the commit that added this paragraph). They remain in the git history, which we did not rewrite, so that every commit hash cited in the paper stays valid.

## 8. Repository map

| Folder | Contents |
| --- | --- |
| `Madlyn_Manneh/final_session/` | Baseline `team8_final` (`team8_fill.py`, `FILL_RULE.md`, development and official records, ablations) |
| `Madlyn_Manneh/final_session/llm/` | Submitted `team8_llm` (`team8_llm.py`, cached rewrites), the LLM selection rule, all LLM-variant results, failure-case figures |
| `Rustam_Shangareev/final433/` | GPU runs on the 433 users: history and profile arms, supplied Ranker, Encoder rewrites, top-20 reranks, knowledge rewrites |
| `Abaidullah_Seikh/Project/Final433/` | Repeat-first comparisons on the 433 users |
| `paper/` | The Session 4 team paper (`team8_paper.md`); the final paper is submitted as a PDF |
| Earlier sessions | Each member's Session 1 to 4 work; per-user outputs are no longer tracked |
