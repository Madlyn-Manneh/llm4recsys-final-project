# Team 8 official GPU experiments

This folder reproduces the official RQ2 comparisons, the shared RQ1 rankings, the supplied Ranker with both presentation orders, and the RQ4 profile ablation. All nine runs use the official 500 users and the same ordered top-50 CBF pool. The team README describes the submitted V4 benchmark.

## Reproduce

Inputs are the instructor's `FAR_Trans_FKN_Final.zip`, the directory containing the four original FAR-Trans CSVs, and a local snapshot of `Qwen/Qwen3-1.7B` at revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. The launcher verifies the course files, data and prompt sources. The preparation notebook also verifies the checkpoint and requires the same contexts and ordered candidates as the paper. [FAR-Trans dataset](https://researchdata.gla.ac.uk/1658/) · [Qwen snapshot](https://huggingface.co/Qwen/Qwen3-1.7B/tree/70d244cc86ccca08cf5af4e1e306ecf908b1ad5e)

The recorded runs used Python 3.11.5, PyTorch 2.9.1 with CUDA 12.8, Transformers 4.57.6 and four idle NVIDIA H100 80 GB GPUs indexed 0–3. Install the CUDA 12.8 PyTorch build for your Linux environment. [PyTorch installation](https://pytorch.org/get-started/previous-versions/)

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.9.1
python -m pip install transformers==4.57.6 nbclient nbformat ipykernel
```

From the repository root, pass the three local input paths and a new output directory outside the repository:

```bash
python Rustam_Shangareev/session4/reproduce.py \
  --course-archive /path/to/FAR_Trans_FKN_Final.zip \
  --data-dir /path/to/FAR-Trans \
  --model-dir /path/to/Qwen3-1.7B-70d244cc \
  --output-dir /tmp/team8-official-replay
```

Add `--prepare-only` to verify the inputs and freeze the candidate pool without a GPU. The full command runs the five notebooks in order. It saves executed notebooks in `executed/` and the metrics in `results/official_summary.json` and `results/rq4/rq4_official_summary.json` under the run directory. Keep the run directory private since it contains customer IDs.

## Settings and evidence

The notebooks retain the original prompts, fixed user batches, float32 greedy decoding with TF32 and thinking disabled, and the CBF fallback for invalid results. Summary and ranking budgets are 120 and 60 new tokens, with 512 for the supplied Ranker. The preparatory CBF run uses `PYTHONHASHSEED=0`. The RQ4 comparison uses the verified C rankings from the same reproduction and records whether the C scores match the archive. Wall times depend on hardware.

- `official_summary.json` contains the full-precision results, fallbacks, timing, coverage and paired diagnostics for the seven initial runs and classical baselines.
- `rq4_official_summary.json` contains the D/E metrics, D−C and E−D paired counts, exact top-10 agreement and profile availability.

The published notebooks adapt the original JupyterHub setup to take local paths from the launcher. The prompt files are the pinned Session 3 implementations. Dastan's files and Madlyn's E implementation come from team commit `c0ccb7aded1da21b0e4e77e08b7878ee48e4b4cd`. OpenAI Codex Desktop (CLI `0.169.0-alpha.11.1`, model `gpt-6.2-sol`) assisted with implementing, running and verifying the experiments.
