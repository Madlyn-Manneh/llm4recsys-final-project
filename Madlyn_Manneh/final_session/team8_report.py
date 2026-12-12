"""Team 8 reporting run (after the committed selection; nothing here changes the choice).

Usage: python team8_report.py --package-dir P --data-dir D --fill-dir F --rewrites-dir R
                              --csv-dir C --summary S
  F  folder with the committed team8_fill.py (Madlyn_Manneh/final_session)
  R  folder with one subfolder per cutoff (YYYY-MM-DD) holding original_text.json and
     generated_text.json (Rustam's Encoder rewrites). A missing cutoff skips the Encoder rows.
  C  folder for per-variant official CSVs (contain customer IDs; keep outside the repo)
  S  JSON summary to write (aggregate numbers only)
Development cohorts: every fill at cap 10, including the Qwen Encoder fill, and the split
between returning customers and new-asset-only buyers (development labels only).
Official 433 users: reporting-only variants, each scored by the instructor's evaluator.
Never prints a customer ID.
"""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SELECTED = ('weighted', 10, 'itemcf')


def main():
    p = argparse.ArgumentParser()
    for a in ('--package-dir', '--data-dir', '--fill-dir', '--rewrites-dir', '--csv-dir', '--summary'):
        p.add_argument(a, required=True)
    args = p.parse_args()
    package = Path(args.package_dir).resolve()
    sys.path.insert(0, str(Path(args.fill_dir).resolve()))
    import team8_fill as t
    starter, encoder = t.load_modules(package)

    def encoder_vectors(w, cutoff):
        folder = Path(args.rewrites_dir) / cutoff
        if not (folder / 'generated_text.json').exists():
            return None, 'missing'
        original = json.loads((folder / 'original_text.json').read_text(encoding='utf-8'))
        generated = json.loads((folder / 'generated_text.json').read_text(encoding='utf-8'))
        ours = {i: encoder.source_text(w.assets[i]) for i in w.eligible}
        if original != ours or set(generated) != set(ours):
            return None, 'original text or asset set differs from the starter'
        return encoder.combine_views(encoder.tfidf(original), encoder.tfidf(generated)), 'ok'

    def ranking(w, uid, prefix, cap, fill, enc):
        if fill != 'encoder':
            return w.rank(uid, prefix, fill, cap)
        chosen = w.prefix(uid, prefix)[:cap]
        seen = set(chosen)
        scores = encoder.history_scores(w.history.get(uid, {}), enc)
        rest = sorted((i for i in w.eligible if i not in seen), key=lambda i: (-scores.get(i, 0.0), w.recent_rank[i]))
        return chosen + rest[:t.K - len(chosen)]

    summary = {'fill_script_sha256': hashlib.sha256((Path(args.fill_dir) / 'team8_fill.py').read_bytes()).hexdigest(),
               'report_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'development': {}, 'official': {}}
    dev_variants = [('weighted', 10, f) for f in ('recentpop', 'itemcf', 'p3', 'tfidf', 'encoder')]
    print('DEVELOPMENT (cap 10; mean nDCG@10 per segment)')
    for cutoff in t.DEV_CUTOFFS:
        w = t.Window(starter, encoder, args.data_dir, cutoff)
        enc, status = encoder_vectors(w, cutoff)
        allowed = set(w.eligible)
        users = w.cohort()
        segment = {}
        for u in users:
            held = {i for i in w.history.get(u, {}) if i in allowed}
            segment[u] = 'returning' if (w.truth[u] & allowed) & held else 'new_assets_only'
        result = {'users': len(users), 'encoder_status': status, 'segments': {}}
        for seg in ('all', 'returning', 'new_assets_only'):
            members = [u for u in users if seg == 'all' or segment[u] == seg]
            row = {'users': len(members)}
            for v in dev_variants:
                if v[2] == 'encoder' and enc is None:
                    continue
                vals = [starter.ndcg10(ranking(w, u, *v, enc), w.truth[u] & allowed) for u in members]
                row['+'.join(map(str, v))] = sum(vals) / len(vals) if vals else None
            result['segments'][seg] = row
        summary['development'][cutoff] = result
        for seg, row in result['segments'].items():
            cells = ' '.join(f"{k.split('+')[2]}={row[k]:.4f}" for k in row if k != 'users')
            print(f"{cutoff} {seg:<16} n={row['users']:<4} {cells}")
        print(f'{cutoff} encoder rewrites: {status}')

    print('OFFICIAL 433 (reporting only; instructor evaluator)')
    w = t.Window(starter, encoder, args.data_dir, t.OFFICIAL_CUTOFF)
    enc, status = encoder_vectors(w, t.OFFICIAL_CUTOFF)
    summary['official']['encoder_status'] = status
    users = (package / 'users.txt').read_text().split()
    allowed = set(w.eligible)
    official_variants = [('weighted', 10, 'recentpop'), SELECTED, ('count', 10, 'itemcf'),
                         ('recency', 10, 'itemcf'), ('weighted', 10, 'p3'), ('weighted', 10, 'tfidf'),
                         ('weighted', 10, 'encoder')]
    out = Path(args.csv_dir)
    out.mkdir(parents=True, exist_ok=False)
    per_user = {}
    for v in official_variants:
        if v[2] == 'encoder' and enc is None:
            print(f"{'+'.join(map(str, v)):<28} skipped (encoder rewrites: {status})")
            continue
        name = '+'.join(map(str, v))
        path = out / (name.replace('+', '_') + '.csv')
        with path.open('w', newline='', encoding='utf-8') as f:
            wr = csv.writer(f)
            wr.writerow(['method', 'user_id', 'rank', 'ISIN'])
            for u in users:
                r = ranking(w, u, *v, enc)
                for n, isin in enumerate(r, 1):
                    wr.writerow([name, u, n, isin])
        run = subprocess.run([sys.executable, '-B', 'fkn_final_evaluate.py', '--data-dir', str(Path(args.data_dir).resolve()),
                              '--predictions', str(path.resolve())], cwd=package, capture_output=True, text=True)
        if run.returncode != 0:
            raise SystemExit(f'evaluator rejected {name}; stopping')
        report = json.loads(run.stdout)
        per_user[v] = {u: starter.ndcg10(ranking(w, u, *v, enc), w.truth.get(u, set()) & allowed) for u in users}
        summary['official'][name] = {'ndcg_at_10': report['metrics']['ndcg_at_10'],
                                     'protocol_sha256': report['protocol_sha256'],
                                     'csv_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    for v in list(per_user):
        if v == SELECTED:
            continue
        d = [per_user[v][u] - per_user[SELECTED][u] for u in users]
        summary['official']['+'.join(map(str, v))]['minus_selected'] = {
            'mean_delta': sum(d) / len(d), 'better': sum(x > 0 for x in d),
            'same': sum(x == 0 for x in d), 'worse': sum(x < 0 for x in d)}
    for name, row in summary['official'].items():
        if isinstance(row, dict):
            extra = ''
            if 'minus_selected' in row:
                m = row['minus_selected']
                extra = f"  vs selected {m['mean_delta']:+.4f} ({m['better']}/{m['same']}/{m['worse']})"
            print(f"{name:<28} {row['ndcg_at_10']:.6f}{extra}")
    Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary).write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print('REPORT DONE')


if __name__ == '__main__':
    main()
