Timestamp (UTC): 2026-11-29T16:13:51.472704+00:00

# Frozen official comparison plan

Comparison only, not the team submission. Rule unchanged from Session 3 (scripts/hw3_repeat_first.py e1401a71…), variant V2: previously bought assets first, by pre-cutoff Buy count (ties: recency, model order, frozen CBF order). Arms: A, C (as run by Rustam); C+R and A+R = rule limited to the 50 frozen candidates; B1 = A+R-all and C+R-all = rule over all eligible assets. Invalid or missing model rankings fall back to the frozen CBF top 10 before the rule. No variant is selected on official labels.

Additional fixed comparisons: Latest buy, Latest buy or sell, Popularity, unchanged frozen CBF, and supplied Ranker. Report official and starter scoring cross-checks, all-user and buyer nDCG@10, invalid/fallback counts, recorded generation times, and isolated rule times. Paired counts only; no significance tests. No model runs.

The Session 3 rule file SHA-256 is e1401a71475dcd50c0db56f01284f0086e76a6d12f1e0d9846c1a088a067c437.

Status at freeze: no scores computed. Instructor final protocol and evaluator are unavailable locally. Do not substitute the supplied starter protocol for the instructor protocol. Resume only after obtaining the missing authoritative inputs.

## Amendment 1

Timestamp (UTC): 2026-11-29T16:24:00.100946+00:00

User-authorized path change: use `team_rankings_private/` and `official_summary.json` as read-only inputs in place of `inputs/rustam/` and `inputs/official_summary.json`. Do not create `inputs/`. All previously frozen text above is retained.

User-authorized protocol reconstruction: run `../Session 3/starter.py` (SHA-256 c19b21adeb824737d09835fb5b8818e2d310fee83e5af909eaf8897ea1705b24) with `PYTHONHASHSEED=0`, `--users-file team_rankings_private/users.txt`, `--cutoff 2021-09-01`, `--horizon-days 60`, `--candidate-count 785`, and output directory `outputs/official_all_cand`. Use the existing Session 1 FAR-Trans dataset read only. Keep logs under outputs and do not print their contents. Disable Python bytecode writes to protect imported source directories.

Required gates: (1) reconstructed protocol hash equals `prepared.json` `protocol_sha256` and the supplied `starter_protocol.json` hash; (2) eligible assets equal 785 and buyers equal 71; (3) all 500 users have the same first 50 candidates as `candidate_order.jsonl`, in the same user order as supplied `users.txt`; (4) Latest buy, Latest buy or sell, CBF, and Popularity scores equal `official_summary.json` to four decimals; (5) A, C, and raw rankings scored from supplied JSONL files equal `official_summary.json` to four decimals, with strict ranking validation. Report exact hash comparisons without silently changing protocol fields or response hashes. If any gate fails, stop and report the failed check; only if all pass treat the reconstruction as the official protocol and continue.

The instructor evaluator status is: "not run, evaluator not on this machine". If all gates pass, validate B1 using starter `validate_ranking`. B1 is a comparison, not the submission.

Continuation retains V2 without tuning: A+R and C+R within frozen top 50; B1 = A+R-all and C+R-all over all eligible assets. Supplied rows with `fallback=true` already contain the CBF top 10 and receive the rule normally. Time the rule step alone. Paired buyer counts only: B1 versus Latest buy, B1 versus A, C+R-all versus C, A+R versus A. Report repeat-buyer and repeat-asset frozen-candidate coverage.

For each development cohort (main 200, block 201–300, block 301–400), report whether cutoff and horizon equal the reconstructed official protocol. If any match, report B1, Latest buy, A+R-all, and C+R-all nDCG@10, buyer count, and B1 versus Latest buy paired counts on official users never used in any of these development cohorts, labeled "clean comparison". No significance tests, model runs, or selection on official scores. Save aggregates only outside outputs, scan new or updated deliverables for the specified customer-ID pattern, print hashes, and do not commit.

### Amendment 1 execution path-resolution note

Timestamp (UTC): 2026-11-29T16:26:50.035949+00:00

Before scoring, the approved input directory and summary were found relocated under `Rustam/`. The first starter invocation failed on the absent users-file path before producing a protocol or any scores. The relocated ZIP and summary match their previously recorded SHA-256 values. Resolve the same read-only inputs as `Rustam/team_rankings_private/` and `Rustam/official_summary.json`; retain every protocol setting and gate above. Preserve the failed attempt log and use a separate retry log. No input files are moved or modified by this work.

## Amendment 2

Timestamp (UTC): 2026-11-29T16:32:16.636483+00:00

User-authorized replacements for Gates 1 and 3; all earlier frozen text is retained. This amendment is written before any further scoring.

Gate 1: repeat the same starter command with `--candidate-count 50`, output to `outputs/official_50`, and a separate private log. Require its internal `protocol_hash` to equal the supplied `starter_protocol.json` internal hash, and require complete parsed protocol equality with no differing fields. Record `prepared.json protocol_sha256` as Rustam's pipeline hash, not an equality gate.

Gate 3 is informational only: report the venv Python version (observed 3.14.4; Rustam recorded 3.11.5), the number of users with identical ordered candidates in the 50-candidate reconstruction, the number with identical sets but different order, and the number with different sets. Rustam's `candidate_order.jsonl` is authoritative. Use the 785-candidate reconstruction only for history, eligible assets, truth, and CBF ordering after frozen candidates in all-eligible variants. Report B1 users whose top 10 reach that CBF-fill tier and how many are in the non-matching candidate group.

Gate 5 remains a stop gate: score supplied A, C, and raw rankings with starter CLI `--stage ranker --responses ... --on-invalid error`, using the 785-candidate protocol, and require both all-user and buyer nDCG@10 to match the official summary to four decimals. Technical response adapter: supplied rows carry the 50-candidate hash. Create private copies under `outputs/` replacing only `protocol_hash` with the independently reconstructed 785-candidate hash. Verify all other fields, including user order, ranked IDs, fallback and repair flags, are identical to source. This is scoring-protocol adaptation only, not a ranking repair or change to inputs. Preserve the existing 785 reconstruction, and use separate scoring output subdirectories with exactly that protocol and allowed universe.

Continue only after the corrected stop gates pass. Import the unchanged Session 3 `repeat_first` function and call fixed V2. For each user, the restricted universe is the authoritative frozen 50; the all-eligible universe orders those 50 first and the reconstructed CBF remainder afterward. Model order supplies the first tie-break positions, then frozen candidate order, then CBF remainder. Already-fallback rankings are used normally. Time only rule application over all 500 users. Validate B1 using starter `validate_ranking`. No model runs or significance tests.

Keep all paired, overlap, repeat-coverage, and clean-comparison requirements of Amendment 1. B1 and A+R-all are aliases and must be reported as such. Save aggregates only outside outputs, run the customer-ID scan, print SHA-256 of new or updated files, and do not commit.
