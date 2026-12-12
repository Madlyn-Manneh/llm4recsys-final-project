# RQ1: official repeat-first comparison

Apply the fixed Session 3 repeat-first rule (V2) to Rustam's official GPU rankings. **Comparison only, not the submission; the team submits V4.** A is structured features; C is the fact-preserving summary. B1 is A+R-all.

## Private inputs and prerequisites

- Rustam's `team_rankings_private.zip` contains course user IDs and is shared privately, **not in the repo**. Extract under `Final/Rustam/` so its files are in `Rustam/team_rankings_private/`. Also obtain the private `Rustam/official_summary.json`.
- FAR-Trans data at `../Session 1/FAR-Trans/`; the existing Python environment at `../Session 2/.venv/bin/python` (this run: Python 3.14.4).
- Unchanged `../Session 3/starter.py`: SHA-256 `c19b21adeb824737d09835fb5b8818e2d310fee83e5af909eaf8897ea1705b24`.
- Unchanged `../Session 3/scripts/hw3_repeat_first.py`: SHA-256 `e1401a71475dcd50c0db56f01284f0086e76a6d12f1e0d9846c1a088a067c437`, plus its existing Session 3 imports. The overlap analysis also needs Session 3 development contexts/protocols and cohort files at the paths used in the script.

Keep inputs read-only. Private outputs, predictions, and logs stay out of Git.

## Reproduce

Run from `Final/`, with the private prerequisites present and fresh output destinations. The commands below are the successful commands used, expressed with relative paths. Scoring destinations refuse overwrite. Results and paired counts reproduce; timestamps and measured rule timings vary.

```bash
mkdir -p outputs

PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 "../Session 2/.venv/bin/python" "../Session 3/starter.py" run --data-dir "../Session 1/FAR-Trans" --users-file "Rustam/team_rankings_private/users.txt" --cutoff 2021-09-01 --horizon-days 60 --candidate-count 50 --output-dir "outputs/official_50" --on-invalid error > "outputs/official_50.log" 2>&1

PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 "../Session 2/.venv/bin/python" "../Session 3/starter.py" run --data-dir "../Session 1/FAR-Trans" --users-file "Rustam/team_rankings_private/users.txt" --cutoff 2021-09-01 --horizon-days 60 --candidate-count 785 --output-dir "outputs/official_all_cand" --on-invalid error > "outputs/official_all_cand_retry.log" 2>&1

PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 "../Session 2/.venv/bin/python" "scripts/official_repeat_first.py" gates

PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 "../Session 2/.venv/bin/python" "scripts/official_repeat_first.py" finish
```

`gates` must pass before `finish`. The latter writes `results/official_comparison.json` and `.md`. Private response copies change only the protocol hash for strict 785-candidate scoring; supplied rankings and fallback flags remain unchanged. `official_protocol_check.py` records the superseded Amendment 1 checks; it is not part of this reproduction sequence.

## Key results

| Method | nDCG@10: all 500 | nDCG@10: 71 buyers |
|---|---:|---:|
| A | 0.0370 | 0.2606 |
| C | 0.0337 | 0.2373 |
| A+R | 0.0416 | 0.2927 |
| C+R | 0.0400 | 0.2814 |
| B1 / A+R-all | 0.0608 | 0.4285 |
| C+R-all | 0.0594 | 0.4183 |
| Latest buy | 0.0642 | 0.4523 |

Paired counts among the 71 buyers; no significance tests:

| Comparison | Improved | Unchanged | Worsened |
|---|---:|---:|---:|
| B1 vs Latest buy | 20 | 33 | 18 |
| B1 vs A | 33 | 30 | 8 |
| C+R-all vs C | 34 | 31 | 6 |
| A+R vs A | 15 | 48 | 8 |

## Checks

- 50-candidate protocol identical to Rustam's: **True**; internal hash `26dcdc2dd055f396edce7ba8619e5024038e5573baf60c3a9f95b6ec307ef9ba`.
- A, C, raw, and all four baselines match the official summary to **4 decimal places**, for all users and buyers: **True**.
- Candidate order identical for **481/500** users: **18** same-set/different-order cases and **1** different-set case. Local Python **3.14.4**, Rustam **3.11.5**. Rustam's frozen candidates were used; these diagnostics are informational.
- Strict starter scoring and starter format checks passed: **True**; **0 invalid saved rankings**. Existing valid fallback rankings receive the rule normally.
- Official evaluator: **not run on these files; evaluator not on this machine**.
- No model runs, significance tests, or selection/tuning on official scores. Reports contain aggregates only; the ID scan passed.
