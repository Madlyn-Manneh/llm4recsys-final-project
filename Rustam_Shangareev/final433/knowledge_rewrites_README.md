# Exploratory knowledge rewrites for the Encoder

Each cutoff contains the two ISIN-to-text JSON mappings used by the course Encoder.
Use encoder.tfidf(original_text) as the matched control and
encoder.combine_views(encoder.tfidf(original_text), encoder.tfidf(generated_text)) for the Qwen variant.
Fit the TF-IDF separately for each cutoff. The mappings use only eligible asset metadata and positive prices strictly before that cutoff.
Generation uses the knowledge prompt in metrics.json and a 160-token budget, with the source text as fallback for empty or over-60-word results.
The one-off model cost is recorded in metrics.json. The same rewrites are reusable across users.
