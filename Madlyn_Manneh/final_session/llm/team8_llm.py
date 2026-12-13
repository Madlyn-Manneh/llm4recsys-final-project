"""team8_llm: the team's submitted LLM-based method (LLM_SELECTION_RULE.md, variant fill_course).

Weighted repeat prefix from team8_fill.py (each past Buy adds 0.5^(age/90 days), at most 10
assets), then the remaining places ranked by the course Encoder: a buy-count-weighted TF-IDF
profile over the original asset descriptions combined with their Qwen3-1.7B paraphrases.
The paraphrases are cached (one JSON per cutoff); no GPU is needed to rank.

Usage:
  python -B team8_llm.py --package-dir P --data-dir D --fill-dir F --rewrites-dir R --out-dir O
P: the instructor's FAR_Trans_GSB_FKN_Final_433_v2 folder. D: the FAR-Trans CSV folder.
F: the folder holding team8_fill.py. R: the folder holding original_text.json and
generated_text.json for the 2021-09-01 cutoff. O: a new folder (must not exist).
Writes O/predictions.csv (method team8_llm, 10 eligible ISINs per user) and O/run.json.
Never prints a customer ID.
"""
import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

METHOD = 'team8_llm'
MODEL = {'model': 'Qwen/Qwen3-1.7B', 'revision': '70d244cc86ccca08cf5af4e1e306ecf908b1ad5e',
         'rewrite_calls_2021_09_01': 719, 'rewrite_seconds_h100': 32.0, 'invalid_rewrites': 0,
         'note': 'Rewrites generated once by Rustam on one H100 (float32, greedy, thinking off, '
                 'batch 32, 160 new tokens), cached as generated_text.json and reused here.'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ('--package-dir', '--data-dir', '--fill-dir', '--rewrites-dir', '--out-dir'):
        p.add_argument(x, required=True)
    a = p.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    rewrites = Path(a.rewrites_dir)

    started = time.perf_counter()
    sys.path.insert(0, str(Path(a.fill_dir).resolve()))
    import team8_fill as t
    starter, encoder = t.load_modules(Path(a.package_dir).resolve())
    w = t.Window(starter, encoder, a.data_dir, t.OFFICIAL_CUTOFF)
    users = Path(a.package_dir, 'users.txt').read_text().split()
    allowed = set(w.eligible)

    ours = {i: encoder.source_text(w.assets[i]) for i in w.eligible}
    original = json.loads((rewrites / 'original_text.json').read_text(encoding='utf-8'))
    generated = json.loads((rewrites / 'generated_text.json').read_text(encoding='utf-8'))
    if original != ours or set(generated) != set(ours):
        raise SystemExit('cached rewrites do not match the eligible assets and their descriptions; stopping')
    vectors = encoder.combine_views(encoder.tfidf(ours), encoder.tfidf(generated))

    rows = 0
    with (out / 'predictions.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['method', 'user_id', 'rank', 'ISIN'])
        for u in users:
            chosen = w.prefix(u, 'weighted')[:10]
            seen = set(chosen)
            scores = encoder.history_scores(w.history.get(u, {}), vectors)
            rest = sorted((i for i in w.eligible if i not in seen),
                          key=lambda i: (-scores.get(i, 0.0), w.recent_rank[i]))
            ranking = chosen + rest[:10 - len(chosen)]
            if len(ranking) != 10 or len(set(ranking)) != 10 or not set(ranking) <= allowed:
                raise SystemExit('invalid ranking produced; stopping')
            for n, isin in enumerate(ranking, 1):
                writer.writerow([METHOD, u, n, isin])
                rows += 1
    seconds = time.perf_counter() - started

    info = {'method': METHOD, 'variant': 'fill_course (LLM_SELECTION_RULE.md)', 'cutoff': t.OFFICIAL_CUTOFF,
            'users': len(users), 'data_rows': rows,
            'generation_seconds_end_to_end_cached_rewrites': seconds,
            'training_seconds': 0, 'fallbacks': 0, 'invalid_outputs': 0,
            'predictions_sha256': sha(out / 'predictions.csv'),
            'script_sha256': sha(__file__), 'fill_script_sha256': sha(Path(a.fill_dir) / 'team8_fill.py'),
            'original_text_sha256': sha(rewrites / 'original_text.json'),
            'generated_text_sha256': sha(rewrites / 'generated_text.json'),
            'rewrites': MODEL}
    (out / 'run.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in info.items() if k != 'rewrites'}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
