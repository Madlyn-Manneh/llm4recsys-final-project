"""Extra analyses for the final paper, requested by the AI review. Prints no customer ID.

Usage: python -B paper_extra.py PACKAGE DATA_DIR FILL_DIR CSV_DIR TOP20_CANDIDATES OUT_JSON
CSV_DIR: the official one-method CSVs written by team8_explore.py run (rerank_control.csv,
fill_course.csv, ...). TOP20_CANDIDATES: the 2021-09-01 candidate_order.jsonl of the top-20
rerank run. Writes aggregates only.
"""
import csv
import json
import random
import sys
from pathlib import Path

pkg, data, fill_dir, csv_dir, top20, out = map(Path, sys.argv[1:7])
sys.path.insert(0, str(fill_dir.resolve()))
import team8_fill as t

starter, encoder = t.load_modules(pkg.resolve())
w = t.Window(starter, encoder, str(data), t.OFFICIAL_CUTOFF)
users = (pkg / 'users.txt').read_text().split()
allowed = set(w.eligible)
truth = {u: w.truth.get(u, set()) & allowed for u in users}
past = {u: set(w.prefix(u, 'weighted')) for u in users}
open_slots = {u: 10 - min(10, len(past[u])) for u in users}


def lists(name):
    rows = {}
    with open(csv_dir / f'{name}.csv', newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            rows.setdefault(r['user_id'], []).append((int(r['rank']), r['ISIN']))
    return {u: [i for _, i in sorted(v)] for u, v in rows.items()}


def latest_buy():
    rows = {}
    with open(pkg / 'reference_metrics' / 'predictions.csv', newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['method'] == 'latest_buy':
                rows.setdefault(r['user_id'], []).append((int(r['rank']), r['ISIN']))
    return {u: [i for _, i in sorted(v)] for u, v in rows.items()}


M = {n: lists(n) for n in ('rerank_control', 'fill_course', 'fill_tfidf', 'encoder_course', 'encoder_original',
                           'rerank_structured_history', 'rerank_raw_history')}
M['latest_buy'] = latest_buy()
ndcg = {n: {u: starter.ndcg10(L[u], truth[u]) for u in users} for n, L in M.items()}


def boot(a, b, sub, B=10000, seed=0):
    d = [ndcg[a][u] - ndcg[b][u] for u in sub]
    rng = random.Random(seed)
    n = len(d)
    means = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return {'users': n, 'mean_delta': sum(d) / n, 'ci95': [means[int(0.025 * B)], means[int(0.975 * B) - 1]],
            'better': sum(x > 0 for x in d), 'same': sum(x == 0 for x in d), 'worse': sum(x < 0 for x in d),
            'lists_differ': sum(M[a][u] != M[b][u] for u in sub),
            'sets_differ': sum(set(M[a][u]) != set(M[b][u]) for u in sub)}


openu = [u for u in users if open_slots[u] > 0]
contrasts = [('fill_course', 'rerank_control'), ('fill_course', 'fill_tfidf'), ('encoder_course', 'encoder_original'),
             ('rerank_structured_history', 'rerank_control'), ('rerank_raw_history', 'rerank_control'),
             ('rerank_control', 'latest_buy')]
res = {'users': len(users), 'users_with_open_slots': len(openu),
       'bootstrap': {'resamples': 10000, 'seed': 0, 'unit': 'user', 'note': 'percentile interval of the mean paired difference'},
       'contrasts_all_users': {f'{a} - {b}': boot(a, b, users) for a, b in contrasts},
       'contrasts_open_slot_users': {f'{a} - {b}': boot(a, b, openu) for a, b in contrasts[:3]}}

buckets = [('1-3', 1, 3), ('4-6', 4, 6), ('7-10', 7, 10)]
res['fill_effect_by_open_slots'] = {}
for lab, lo, hi in buckets:
    sub = [u for u in users if lo <= open_slots[u] <= hi]
    res['fill_effect_by_open_slots'][lab] = {
        'users': len(sub),
        'team8_llm_minus_tfidf_fill': boot('fill_course', 'fill_tfidf', sub, B=2000) if sub else None}

# Repeat-only and novel-only targets (users with at least one target of that kind)
res['by_target_type'] = {}
for kind in ('repeat', 'novel'):
    tgt = {u: {i for i in truth[u] if (i in past[u]) == (kind == 'repeat')} for u in users}
    sub = [u for u in users if tgt[u]]
    res['by_target_type'][kind] = {'users': len(sub), 'ndcg_at_10': {
        n: sum(starter.ndcg10(M[n][u], tgt[u]) for u in sub) / len(sub) for n in M}}

# Rerank loss decomposition against the baseline's first ten of the same 20
cand = {r['user_id']: r['candidate_ids'] for r in map(json.loads, open(top20, encoding='utf-8'))}
res['rerank_decomposition'] = {}
for n in ('rerank_structured_history', 'rerank_raw_history'):
    removed = promoted = changed = 0
    for u in users:
        c10, c20 = cand[u][:10], cand[u][10:]
        r10 = M[n][u]
        removed += len((set(c10) - set(r10)) & truth[u])
        promoted += len((set(r10) & set(c20)) & truth[u])
        changed += r10 != c10
    res['rerank_decomposition'][n] = {'lists_changed': changed, 'purchases_removed_from_top10': removed,
                                      'purchases_promoted_from_11_20': promoted}
Path(out).write_text(json.dumps(res, indent=2) + '\n', encoding='utf-8')
print(json.dumps(res, indent=1))
