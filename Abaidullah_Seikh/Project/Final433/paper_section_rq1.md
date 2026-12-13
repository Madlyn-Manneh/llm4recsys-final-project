# RQ1: Structured history, a fact-preserving summary, and a repeat-first rule


## Research question and comparison


Does a fact-preserving LLM summary of the Buy history improve nDCG@10 over structured features of the same facts? Both arms use the same Qwen3-1.7B revision, ranking prompt and ordered top-50 CBF candidates. Arm A (structured history) lists Buy counts per ISIN, repeated assets and attribute shares, built without an LLM. Arm C (fact-preserving summary) replaces that block with a Qwen summary instructed to name every ISIN with its count and to state the repeats.


The repeat-first rule is deterministic and uses only data before the cutoff. Previously bought assets go first, ordered by Buy count, then by latest Buy date, then by model order. The model's ranking fills the remaining places. The +R variants apply the rule within the 50 candidates. The -all variants may promote any previously bought eligible asset, so they rank outside the 50 candidates. B1 (A+R-all) was chosen on development users 301–400 before any official data existed. CBF+R-all applies the same rule to the plain CBF order; it is the matched control for what the LLM order adds inside the hybrid. No choice was made on official labels.


## Development results


Cutoff 1 June 2021, 30-day window, team development users; these include non-buyers, so the scale differs from the official cohort.


| Method | Main 200 (24 buyers) | Users 201–300 (14 buyers) |
|---|---:|---:|
| A: structured history | 0.0302 | 0.0421 |
| C: fact-preserving summary | 0.0282 | 0.0445 |
| A+R-all | 0.0526 | 0.0507 |
| C+R-all | 0.0530 | 0.0507 |
| Latest buy | 0.0474 | 0.0546 |


C and A showed no consistent difference. The rule raised both arms. On users 301–400, B1 scored 0.0478 against Latest buy's 0.0484.


## Official results (433 users)


All eleven prediction files passed the instructor's evaluator, and every evaluator score equals the starter score at full precision.


| Method | nDCG@10 | Ranks outside the 50 candidates |
|---|---:|:---:|
| CBF, frozen candidate order (matched control) | 0.1920 | No |
| A: structured history | 0.1896 | No |
| C: fact-preserving summary | 0.1900 | No |
| A+R | 0.2805 | No |
| C+R | 0.2809 | No |
| B1 (A+R-all) | 0.4742 | Yes |
| C+R-all | 0.4731 | Yes |
| CBF+R-all (control) | 0.4762 | Yes |
| Latest buy | 0.5017 | Yes |


| Paired comparison | Better / same / worse (433 users) |
|---|---:|
| C vs A | 74 / 291 / 68 |
| A+R vs A | 201 / 199 / 33 |
| C+R vs C | 200 / 198 / 35 |
| B1 vs A | 352 / 57 / 24 |
| C+R-all vs C | 354 / 52 / 27 |
| B1 vs CBF+R-all | 3 / 423 / 7 |
| B1 vs Latest buy | 165 / 65 / 203 |


RQ1 is not supported. C and A differ by +0.0004, and neither beats the unchanged CBF order. The same held on the earlier 500-user list (C 0.0337, A 0.0370). The repeat-first rule raises both arms. Inside the hybrid, the LLM order adds nothing: B1 and the CBF control tie for 423 of 433 users, and the control scores slightly higher. B1 stays below Latest buy and below the team's submitted method, so it is reported as a comparison only.


## Coverage and failure case


397 of 433 users bought again an asset they had bought before the cutoff. These repeats form 1,638 user–asset pairs, but only 495 of them lie among the user's 50 candidates. The rule within the pool therefore reaches 0.2805, below the pool's oracle of 0.3598. Over all eligible assets it reaches 0.4742.


The ranker mostly kept the CBF order: A returned it exactly for 268 of 433 users. The fact-preserving summaries reached the 120-token cap for 311 of 433 users, against 33 for the Qwen summary. Instructing the model to list every ISIN made the summaries long, so most were cut off before the end.


## Reproduction and scope


The rankings for A and C are Rustam's GPU runs. The rule was applied without new model runs, using `hw3_repeat_first.py` (SHA-256 e1401a71…) and `run_433.py`. Rebuilding with the course starter (c19b21ad…, cutoff 1 September 2021, 60 days) reproduced Rustam's 50-candidate protocol and the scores of A, C and the four baselines to four decimals. The CPU rebuild used Python 3.14.4 and matched the candidate order for 421 of 433 users, so Rustam's frozen candidate file was used throughout. The rule took 0.164 s for 433 users over all eligible assets. The plan was written and timestamped before any score.


Dastan designed RQ1 (structured arm A and the fact-preserving summary instruction), the repeat-first rule and its variants, chose B1 on development users 301–400, ran all RQ1 development experiments, and scored the repeat-first comparison and its CBF control on the official cohort through the instructor's evaluator. He also prepared the team's literature scan. Evidence: `Abaidullah_Seikh/Project/Session 3` (commit 728aac8), `Abaidullah_Seikh/Project/Final` and `Abaidullah_Seikh/Project/Final433` (commits d3115cc and e552880).


Dastan used OpenCode (sessions recorded as 1.18.31; 1.19.6 installed by the end) with OpenAI gpt-6-astra to implement, run and check the official comparisons (gpt-6.1-sol for Session 3), and Claude Opus 5.5 in claude.ai for planning, prompts, checking outputs, and drafting this section and the literature scan.
