# Team 8 private handoff

The JSONL fields user_id, stage=ranker, protocol_hash and ranked_ids match the starter. The flags record parse repairs and the unchanged-CBF fallback. Rankings use the same top-50 candidates for all 500 official users.

raw_history uses Rustam's Buy-history text. structured_history uses the published RQ1 features. Both use the same rank prompt with the official 60-day window. The order is in candidate_order.jsonl. To reconstruct eligibility and past histories for B1, run the official starter using users.txt, cutoff 2021-09-01, horizon 60 and PYTHONHASHSEED=0. An all-eligible repeat-first pass can reuse these rankings.

Share privately within the team. The files contain course user IDs. The team benchmark submission is a separately chosen single method.


qwen_summary uses the original Session 3 summary prompt. fact_preserving_summary uses the
published RQ1 prompt that asks to retain ISINs and Buy counts. template_summary is the deterministic
RQ2 summary. The supplied Ranker uses the course prompt and parser in a batched float32 run.
course_ranker_shuffled changes presentation order with seed 0 and keeps the pool and fallback fixed.
