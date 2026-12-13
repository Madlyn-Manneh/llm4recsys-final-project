# Team 8 experiments on the official 433-user cohort

[Official scores, CSV hashes and inference timings](official_433_metrics.json) · [Paper section and CBF comparison](reranking_section.md) · [Run provenance](run_provenance.json)

| Run | Notebook | Aggregate results |
|---|---|---|
| Freeze the starter's top 50 with `PYTHONHASHSEED=0` | [Prepare inputs](prepare_defence433.ipynb) | Candidate-order hash in [run provenance](run_provenance.json) |
| Nine rankers and development Encoder paraphrases | [Official reranking](run_defence433_v2.ipynb) | [Reranking metrics](official_433_metrics.json), [Encoder metrics](encoder_dev_metrics.json) and [Encoder notes](encoder_dev_README.md) |
| Encoder paraphrases at 2021-09-01 | [Official Encoder rewrites](encoder_defence433_official.ipynb) | [Metrics](encoder_official_metrics.json) and [notes](encoder_official_README.md) |
| Rerank the submitted hybrid's top 20 with raw or structured history | [Hybrid reranking](hybrid_top20_defence433.ipynb) | [Inference metrics](hybrid_top20_metrics.json) and [notes](hybrid_top20_README.md) |
| Encoder rewrites using model knowledge across all four cutoffs | [Knowledge rewrites](encoder_knowledge_defence433.ipynb) | [Inference metrics](knowledge_rewrites_metrics.json) and [notes](knowledge_rewrites_README.md) |

Both exploratory runs use the development cutoffs and the official cutoff. The hybrid run checks that the official top ten reproduce the submitted prediction CSV hash before inference. The model's knowledge has no verified as-of date. The exploratory runs did not change the submitted method.

## Reproduce

Use a full clone of the team repository, the instructor's `FAR_Trans_GSB_FKN_Final_433_v2.zip`, the original `FAR-Trans.zip`, and a local snapshot of Qwen3-1.7B at the pinned revision. The launcher verifies the original inputs and fetches the hybrid code and receipt from the local Git history at commits `afca249` and `aec0121`. [FAR-Trans](https://researchdata.gla.ac.uk/1658/) · [Qwen snapshot](https://huggingface.co/Qwen/Qwen3-1.7B/tree/70d244cc86ccca08cf5af4e1e306ecf908b1ad5e)

The recorded run used Python 3.11.5, PyTorch 2.9.1+cu128, Transformers 4.57.6 and one idle H100. In a Linux Python 3.11 environment, install the packages and register its Python kernel.

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.9.1
python -m pip install transformers==4.57.6 nbclient nbformat ipykernel
python -m ipykernel install --user --name python3
```

Run from the team checkout. Use a new working directory outside the repository.

```bash
python Rustam_Shangareev/final433/reproduce.py \
  --course-archive /path/to/FAR_Trans_GSB_FKN_Final_433_v2.zip \
  --far-trans-archive /path/to/FAR-Trans.zip \
  --model-dir /path/to/Qwen3-1.7B-70d244cc \
  --gpu 0 \
  --output-dir /tmp/team8-final433
```

With `--prepare-only`, the command verifies inputs and freezes the candidates on CPU. The completed workflow writes `official_433_metrics.json` at the working directory root. Generated artifacts are under `scratch/fkn-final-433-v1/results/`. Keep the working directory private.

The notebooks preserve the sources used on JupyterHub. The replay launcher changes the working paths and GPU index in memory. The selected code uses greedy float32 generation with TF32 and thinking disabled. The official scorer evaluates the nine ranking files and compares them with the unchanged order of the frozen top-50 candidates.

To re-score the original private ranking archive without GPU inference, use the scorer directly.

```bash
python Rustam_Shangareev/final433/evaluate_rankings.py \
  --package /path/to/FAR_Trans_GSB_FKN_Final_433_v2.zip \
  --data-dir /path/to/extracted/FAR-Trans \
  --rankings /path/to/rankings_433_private.zip \
  --receipt /path/to/inference_receipt.json \
  --profiles /path/to/profile_accounting.json \
  --output /tmp/official_433_metrics.json
```
