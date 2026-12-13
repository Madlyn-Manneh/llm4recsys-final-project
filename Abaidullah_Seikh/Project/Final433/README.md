# Task E: final 433-user comparison

Comparison only, not the team submission. Applies the unchanged frozen repeat-first rule
to Rustam structured-history (A) and fact-preserving-summary (C) rankings.
Private archives, package, datasets, extracted rankings, predictions, and logs are not in the repo.
The prescore plan is `PLAN_433.md`; full aggregate provenance is in `results/official_433.json`.

## Execution

The local working copy is nested at `Final/Final433`; the team clone publishes it at `Project/Final433`.
Paths below reproduce the actual local run. Private inputs must be supplied separately.
`official_433.py` is the requested copy of the previous driver with paths and method lists changed only.
Its historical gates/finish CLI is retained as source, not used for this task. Run `run_433.py` instead;
it uses generic helpers from that copy and imports the unchanged `repeat_first` function with V2.
No prior 500-user data or development cohort is loaded.

Preparation: archive extraction refused existing destinations, validated safe member paths, and
flattened the instructor archive’s single top-level directory into
`../FAR_Trans_GSB_FKN_Final_433_v2/`. Package hashes and user-file byte equality passed before scoring.
The plan was saved before either starter rebuild. All raw subprocess output is retained privately.

Orchestration command (from the local `Final` directory):

```bash
PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 python3 Final433/scripts/run_433.py
# Resume after the shell timeout (completed outputs are verified, not overwritten):
PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 python3 Final433/scripts/run_433.py --resume
```

Initial shell timed out after 120 seconds during evaluator calls. Resumed with --resume; completed rebuilds and strict scores validated and reused, existing CSV bytes checked. Incomplete evaluator call retried; rule-call timings measured on recovery.

### Exact scoring commands, in execution order

Every command below ran with `PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1`.

1. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final`

```bash
python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 50 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_50'
```

2. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final`

```bash
python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_all_cand'
```

3. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433`

```bash
/usr/bin/python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_scores/A' --stage ranker --responses '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_responses/A.jsonl' --on-invalid error
```

4. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433`

```bash
/usr/bin/python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_scores/C' --stage ranker --responses '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_responses/C.jsonl' --on-invalid error
```

5. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433`

```bash
/usr/bin/python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_scores/A+R' --stage ranker --responses '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_responses/A+R.jsonl' --on-invalid error
```

6. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433`

```bash
/usr/bin/python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_scores/C+R' --stage ranker --responses '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_responses/C+R.jsonl' --on-invalid error
```

7. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433`

```bash
/usr/bin/python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_scores/B1' --stage ranker --responses '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_responses/B1.jsonl' --on-invalid error
```

8. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433`

```bash
/usr/bin/python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_scores/C+R-all' --stage ranker --responses '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_responses/C+R-all.jsonl' --on-invalid error
```

9. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433`

```bash
/usr/bin/python3 '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py' run --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --users-file '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt' --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_scores/CBF+R-all' --stage ranker --responses '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/official_responses/CBF+R-all.jsonl' --on-invalid error
```

10. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/A.csv'
```

11. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/C.csv'
```

12. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/cbf.csv'
```

13. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/latest_buy.csv'
```

14. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/latest_buy_or_sell.csv'
```

15. **Popularity (first attempt, interrupted by the shell timeout)**. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/popularity.csv'
```

16. **Popularity (retry)**. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/popularity.csv'
```

17. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/A+R.csv'
```

18. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/C+R.csv'
```

19. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/B1.csv'
```

20. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/C+R-all.csv'
```

21. Working directory: `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2`

```bash
python3 fkn_final_evaluate.py --data-dir '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans' --predictions '/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/outputs/CBF+R-all.csv'
```

Reproduction reruns refuse existing output directories. Starter rebuild/strict-scoring
subdirectories also contain private multi-method intermediate CSVs; the eleven top-level
method CSVs are the evaluator inputs, each with exactly one method and 4,330 rows.

# Official 433-user repeat-first comparison

**Comparison only, not the team submission. Frozen V2; no tuning.**

All scores and paired counts use all 433 users. B1 = A+R-all.

| Method | Starter nDCG@10 | Evaluator nDCG@10 | Exact equality | Rule seconds |
|---|---:|---:|---|---:|
| A | 0.18959415993213435 | 0.18959415993213435 | True | — |
| C | 0.18996035498425778 | 0.18996035498425778 | True | — |
| CBF | 0.19189156453440592 | 0.19189156453440592 | True | — |
| Latest buy | 0.5017324973355878 | 0.5017324973355878 | True | — |
| Latest buy or sell | 0.4875304836369749 | 0.4875304836369749 | True | — |
| Popularity | 0.21638089490466908 | 0.21638089490466908 | True | — |
| A+R | 0.28045870080325197 | 0.28045870080325197 | True | 0.015467544 |
| C+R | 0.28085405013761494 | 0.28085405013761494 | True | 0.015140696 |
| B1 | 0.4741537688035848 | 0.4741537688035848 | True | 0.163970148 |
| C+R-all | 0.4730704166278615 | 0.4730704166278615 | True | 0.163059121 |
| CBF+R-all | 0.47622075950657444 | 0.47622075950657444 | True | 0.157892139 |

B1 and C+R-all: **ranks outside the 50 candidates**. A+R and C+R are restricted
to the frozen 50. CBF+R-all uses plain reconstructed CBF order over all eligible assets.
It measures what the LLM order adds inside the hybrid.

## Paired counts

| Comparison | Better | Same | Worse |
|---|---:|---:|---:|
| A+R vs A | 201 | 199 | 33 |
| C+R vs C | 200 | 198 | 35 |
| B1 vs A | 352 | 57 | 24 |
| C+R-all vs C | 354 | 52 | 27 |
| B1 vs CBF+R-all | 3 | 423 | 7 |
| B1 vs Latest buy | 165 | 65 | 203 |

Exact score equality, all 433 users; no significance tests.

## Repeat coverage

- users_with_repeat_purchase: **397**
- repeat_user_asset_pairs: **1638**
- repeat_user_asset_pairs_inside_frozen50: **495**
- users_with_repeat_purchase_inside_frozen50: **263**

## Checks and evaluator

- Nonempty evaluation users: 433.
- Exact 50-candidate starter protocol equality: passed.
- All six score reproduction gates at four decimals: passed.
- Dataset and package checksum gates: passed; package and Rustam user files are byte-identical.
- Strict starter CLI scoring: all seven A/C and hybrid rankings passed, no invalid rankings at scoring; this step added no repairs or fallbacks. The supplied files already contain Rustam's CBF fallbacks (A: 2; C: 1, plus 4 parse repairs).
- Each published method has a private CSV with 4,330 data rows; evaluator validates user/asset/rank coverage.
- Protected input hashes unchanged: true.
- Ran package evaluator from package folder on all 11 method prediction CSVs.
- All evaluator scores equal starter at full precision: True.
- Candidate matching: {"candidate_count_50": {"matching_users": 421, "users": 433}, "all_eligible_first50": {"matching_users": 421, "users": 433}}.
- Rustam frozen candidates are authoritative for A/C hybrids.
- Rule runtime total: 0.5155296480006655 seconds.
- Rule calls only over 433 users per method; excludes preparation and scoring.

## Inputs and SHA-256

- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/course_ranker_rankings.jsonl`: `953e164cda11402a2cc977175d2a9e964a053e562de9453a42a0c2926f06b4a8`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/model.json`: `4d32cddeaf0a250e7707f45b67ae709818250242be101d5ff5d156f7cf0c6338`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/structured_history_rankings.jsonl`: `5a6dda96bf5092b4d79c97ac65fb3acebdf410187105691cbb605c4da31e5900`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/template_summary_rankings.jsonl`: `e3244057c9f95447cd02e9d64ad011a71f4aee8cf611e0ae2aeeb307fdee8154`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/starter_protocol.json`: `ccf555b7c3e03f35d8911fb9eb29d56d3e66800704eee62692d4890ed2362f53`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/candidate_order.jsonl`: `5258d551f007608a794874b169d3cfcb84f0117e67b217803270c8af255d058e`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/users.txt`: `eaf915bb84a1c9753164745544a62c3e555fbf45f992a9d002f6b4e84a8a000a`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/README.md`: `3fcc5a1343280bde19faab324b3b9cf0cdf01af8b88c19d69c401c5498e7b836`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/stage_timings.json`: `26330c9e22771933f7159a1a8787009b45ce6bc939eedafd54c56aa996f2303b`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/e_shuffled_profile_rankings.jsonl`: `11b5f5e19a9b7738c10d8f5a603226535521c8333ff3d060394123b2dd34fb44`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/fact_preserving_summary_rankings.jsonl`: `74da4944d2d66e7d49e69d79b65e0cd2bfe6197f4033bae7a2e86502aeb1f619`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/qwen_summary_rankings.jsonl`: `02baeab90e143b7f0d1fc2a79849476f2d5779b2c09b794f83a59da1a9ae189b`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/prepared.json`: `74aefc0be56abed66b9915a6257301dcf538e6ed1952b91a7b48b1bf9d27eaa4`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/course_ranker_shuffled_rankings.jsonl`: `4df1605f20237745c572d0c0fd3deecafb1285248904a859ff5e0b46abd8baa3`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/d_profile_rankings.jsonl`: `0fc367f0de6d124e31d603a17c8b3d96212b17b878f9b8f53f1004ec73af2e68`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/Rustam/rankings_433/raw_history_rankings.jsonl`: `b9df41ec077c56f9b478454e74d7f3e25c773e09397fb16c6b064c1f3d2ccff6`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/starter.py`: `c19b21adeb824737d09835fb5b8818e2d310fee83e5af909eaf8897ea1705b24`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/scripts/hw3_repeat_first.py`: `e1401a71475dcd50c0db56f01284f0086e76a6d12f1e0d9846c1a088a067c437`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 3/scripts/hw3_paired_analysis.py`: `698c23dada16cf429c2ca2628b19c690ea1378e38b5c516d541dce9ab2967163`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final433/PLAN_433.md`: `5a34be1cfa96eff12c3a5c69a9e9859441c6c47573e1046d33478530fa0c82b1`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2/fkn_final_evaluate.py`: `f1d0db35c230da6630ed66a3005d1c8efd47f5bc0c5c2a2b41cbace205f76e1e`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2/protocol.json`: `6bd2b7ef52c4e213f82537c73247e8d920ffcaa8430bff7153015ec23ea764a9`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2/users.txt`: `eaf915bb84a1c9753164745544a62c3e555fbf45f992a9d002f6b4e84a8a000a`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/FAR_Trans_GSB_FKN_Final_433_v2/far_trans_starter/starter.py`: `c19b21adeb824737d09835fb5b8818e2d310fee83e5af909eaf8897ea1705b24`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final paper work/rankings_433_private.zip`: `401954f5f8054fd8fcfd519a166f468755cf1373de28cae07412d29b6efbd5b2`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Final/Final paper work/FAR_Trans_GSB_FKN_Final_433_v2.zip`: `fbe7be43a5046d0364bbfbeb97356055fb71d0b1b797fe9f573aa5e79e9f06b8`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans/transactions.csv`: `358871fa1311a802799df86e56c3d633513566965b01412d058e0f8fbe6cd54b`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans/asset_information.csv`: `33f9897b14087068fba53a0bc9e24a0031b096bd3ad3e977e534153f29b7a590`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans/customer_information.csv`: `c4ad52ebca90e32bf3df5eb64f362b7a3437b77d978b22627cc46927fe7064af`
- `/home/dastan/Recommender Systems/Abaidullah_Seikh/Project/Session 1/FAR-Trans/close_prices.csv`: `6ba1fe8390b31dfb3ab4e3e824910f9e8da4684cb6074cdb82eb6422a323656d`

## AI tools

- OpenCode 1.18.31 (session start) / 1.19.6 (installed at the end); model `openai/gpt-6-astra`.
- Claude Opus 5.5 in claude.ai for planning, prompts, and checking.
