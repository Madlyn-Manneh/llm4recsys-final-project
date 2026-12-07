# FKN Final Project Feedback - Team 8

Abaidullah Seikh, Madlyn Manneh, and Rustam Shangareev

Draft feedback, not a grade or a defence decision.

## C1 - Tell two separate stories

**LLM study:** Lead with the same-candidate comparison between raw purchase history and its summary. Equal numbers of buyers improved and worsened, and the average difference changed direction on the earlier development split. That supports "we did not find a consistent benefit in this setup," not "history text never matters." Present the shuffled-profile experiment as a check of whether the result depends on whose profile is supplied, not as proof that profile fields help. Compare the own-profile arm with the summary-only arm to address that latter question.

**Submission method:** Present `team8_v4` separately as a non-LLM repeat-aware policy chosen by the documented development rule. The reranking oracle bounds only the methods confined to the original candidate pool, not a policy that can rank assets outside it. If you credit any gain specifically to the recency weighting, compare it with the same policy with that weighting removed while keeping the fill rule fixed. Otherwise, claim only a result for the combined policy.

## C2 - Show a valid ranking failure, not just fallback counts

Use the case already in the paper: the only target was in the pool, but a valid summary-conditioned response moved it out of the Top-10. Show its original rank, raw-history rank, and served rank under the summary. This isolates a ranking failure from missing candidates and parser failures. In the main table, distinguish evaluator-scored results from the variants that only passed a format check.

The draft CSV reproduced the reported result on the previous sample. Link the final CSV and evaluator output to the exact generating commit and command. In Credit, distinguish Dastan's experiment and rule design, Madlyn's policy selection and checks, and Rustam's GPU execution and verification. Link the relevant record for each.

Use the new FKN cohort for your final evaluation once it is released.
