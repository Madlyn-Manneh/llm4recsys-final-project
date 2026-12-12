# Task E: frozen repeat-first comparison, 433 users

Prescore registration (UTC): **2026-12-12T16:53:19Z**.

Comparison only, not the team submission. No tuning, model calls, significance tests,
printed customer IDs, prompts, or per-user rows. Evaluation purchases must never be
inspected individually; scoring and repeat coverage may consume them programmatically
and release aggregates only. Do not use the old 500-user input files or Encoder zips.

## Frozen inputs

- Rustam: `Final paper work/rankings_433_private.zip`, SHA-256
  `401954f5f8054fd8fcfd519a166f468755cf1373de28cae07412d29b6efbd5b2`.
- Private extraction: `Final433/Rustam/rankings_433/`, outside git; refuse overwrite.
- Course starter: `../Session 3/starter.py`, SHA-256
  `c19b21adeb824737d09835fb5b8818e2d310fee83e5af909eaf8897ea1705b24`.
- Frozen rule: `../Session 3/scripts/hw3_repeat_first.py`, SHA-256
  `e1401a71475dcd50c0db56f01284f0086e76a6d12f1e0d9846c1a088a067c437`.
- Data: `../Session 1/FAR-Trans/`.
- Instructor's 10 December final evaluator and protocol: required, not yet located.

## Fixed rule and methods

Use the V2 rule already called by `scripts/official_repeat_first.py`: promote
previously bought eligible assets by descending pre-cutoff Buy count, then descending
latest pre-cutoff Buy date, then base ranking extended by candidate order. Fill any
remaining slots from the original base ranking, preserving order. Import the frozen
function unchanged; do not execute its development experiment or selection procedure.

- A = `structured_history`; C = `fact_preserving_summary`.
- A+R and C+R: restrict promotion to Rustam's authoritative frozen 50 candidates.
- B1 = A+R-all, and C+R-all: all eligible assets; label both **ranks outside the 50 candidates**.
- CBF+R-all: identical rule over plain CBF order and all eligible assets. This control
  measures what the LLM order adds inside the hybrid; team-requested comparison only.
- Include unchanged A, C, CBF, Latest buy, Latest buy or sell, and Popularity.

## Reconstruction and stop gates

Use `PYTHONHASHSEED=0`, the extracted `users.txt`, cutoff `2021-09-01`, horizon
60 days. Run the course starter once with candidate count 50 and once with all
eligible assets. Require the 50-candidate protocol to equal Rustam's
`starter_protocol.json`; report the number of users whose first 50 candidates match
`candidate_order.jsonl`. Rustam's frozen candidate order remains authoritative.

Before applying the rule, reproduce all-user nDCG@10 to four decimals:

| Method | Required |
|---|---:|
| A | 0.1896 |
| C | 0.1900 |
| CBF | 0.1919 |
| Latest buy | 0.5017 |
| Latest buy or sell | 0.4875 |
| Popularity | 0.2164 |

Stop and identify any failed gate. Do not tune, repair rankings, or substitute inputs.

## Reporting and independent evaluation

Report all-user nDCG@10 and paired better/same/worse counts across all 433 users
(exact per-user score equality, no significance tests) for:

1. A+R versus A.
2. C+R versus C.
3. B1 versus A.
4. C+R-all versus C.
5. B1 versus CBF+R-all.
6. B1 versus Latest buy.

Report aggregate repeat coverage: users with an evaluation-window repeat purchase,
repeat user-asset pairs, and pairs inside the frozen 50 candidates. Record rule-call
runtime separately from preparation and evaluation.

Copy `scripts/official_repeat_first.py` to `Final433/scripts/official_433.py`, adapting
paths and method list while preserving rule logic. Save one private predictions CSV
per method under `Final433/outputs/`, columns `method,user_id,rank,ISIN`, exactly
4,330 data rows each. Run the instructor evaluator on every method file:

```text
python3 fkn_final_evaluate.py --data-dir <FAR-Trans> --predictions <file>
```

Report each evaluator score and agreement with the starter score. Save aggregate-only
`Final433/results/official_433.json`, `Final433/results/official_433.md`, and
`Final433/README.md` with purpose, input hashes, exact ordered commands, results,
paired counts, checks, evaluator status, and AI tools. Record the installed OpenCode
version and session model `openai/gpt-6-astra`; credit Claude Opus 5.5 in claude.ai
for planning, prompts, and checking, as specified by the user.

## Publication

Scan publishable files and all staged content using `\b[0-9A-F]{20}\b`; stop on any
match. Only README, plan, aggregate results, and scripts belong in Final433 in the
team clone. The private zip, extracted input, outputs, CSV/JSONL files, and logs must
remain local. Inspect the team clone's initial status; preserve local private copies
when removing prohibited tracked files from its index and update `.gitignore`.
Include the six user-specified existing Final files. After checks, commit
`Final and Final433: repeat-first comparisons, aggregates only`, pull with rebase,
push to main without force, and report commit hash, latest commit stat, and status.
