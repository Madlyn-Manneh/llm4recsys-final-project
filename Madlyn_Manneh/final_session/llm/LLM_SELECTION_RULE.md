# LLM selection rule: which LLM-based variant the team submits

Committed before any development or official score of the variants below.
Drafted with AI assistance (see the AI disclosure).

## Why this rule exists

On 13 December 2026 the lecturer clarified that the LLM is a design constraint: keep the
strongest non-LLM method as the baseline, compare the LLM-based method with it under the
same conditions, and submit the LLM-based variant that performed best on development.

- **Baseline (strongest non-LLM method):** `team8_final` = weighted repeat prefix capped at
  10 + item-CF fill (FILL_RULE.md, commits afca249 and aec0121; predictions SHA-256
  e8beba1b...; official nDCG@10 already known: 0.528884).
- **Submission:** the eligible LLM-based variant with the highest development mean below,
  written as one-method `predictions.csv` with method name `team8_llm`.

## Eligible LLM-based variants (scored on the same users, cutoffs and eligible assets)

| Variant | What the LLM does | Matched control |
|---|---|---|
| `rerank_raw_history` | Qwen3-1.7B reorders the baseline's top 20, shown raw history | `team8_final` (first ten of the same 20) |
| `rerank_structured_history` | As above, shown structured history | `team8_final` |
| `fill_course` | Prefix as baseline; fill ranked by the course Encoder (Qwen paraphrases) | `fill_tfidf` (same prefix, original text only) |
| `encoder_course` | The course Encoder alone over all eligible assets | `encoder_original` |

Rankings and rewrites: Rustam's runs, Qwen3-1.7B revision 70d244cc, greedy, float32.
If the LLM output is invalid, a rerank falls back to the baseline's first ten.

Not eligible, reported only: `fill_knowledge` and `encoder_knowledge`. Their text asks the
model for facts about each asset from its pretraining, which postdates every cutoff, so
they may use information not available before the cutoff.

Already known when this rule was written: the development mean of `fill_course`
(0.5475, commit c5fca49). No score of any other variant was seen.

## Selection

1. Development cohorts and windows of FILL_RULE.md (2021-03-01, 05-01, 07-01).
2. Choose the eligible variant with the highest 3-window mean nDCG@10. On an exact tie,
   take the one listed first in the table above.
3. No official label or score plays any part. The official score of the chosen variant is
   reported whatever it is, with paired better/same/worse counts against the baseline and
   against its matched control.

The other exploration rules still hold: all rows reported, including those that lose.
A variant "improves" on its control only if its 3-window mean is higher AND it is higher
in at least 2 of 3 windows. An official gain without a development gain is reported as
unconfirmed. A result where the LLM variant does not beat the baseline is reported as
"the LLM methods we tested did not improve on the baseline under these conditions".

## Gates checked before scoring (no scores printed)

- Rustam's 20-candidate lists equal our `team8_fill.py` top 20 for every user at every
  cutoff, and their first ten equal `team8_final`. The item-CF score is a float sum over a
  Python set, so the hash seed can swap two assets whose scores differ by rounding only
  (<= 1e-12). Such swaps are allowed in positions 11-20 and counted. Across six seeds the
  top 10 at every cutoff was identical.
- Every LLM ranking has 10 distinct assets drawn from that user's 20.
- The rewrite mappings' original texts equal the starter's `source_text` for every
  eligible asset.
