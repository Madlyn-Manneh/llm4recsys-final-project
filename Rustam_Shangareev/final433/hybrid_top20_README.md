# Exploratory reranking of the team hybrid

The first ten candidate IDs are the matched hybrid control and the fallback.
For the official cutoff, reconstructing those first ten with method team8_final
produces the same predictions.csv SHA-256 as the committed run. The first three
folders are development data. The fourth uses the frozen list of 433 users.

Each cutoff contains candidate_order.jsonl, raw_history_rankings.jsonl and
structured_history_rankings.jsonl. Ranking rows use the earlier JSONL schema.
The protocol_hash field fingerprints the cutoff and its exact candidate order
for this exploration. Build one-method CSVs and score development first.
This archive contains course user IDs and is for private team use.
