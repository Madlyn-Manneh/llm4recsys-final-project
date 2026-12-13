"""Aggregates for the final paper that are not in a committed JSON. Prints no customer ID.
Usage: python paper_checks.py PACKAGE DATA_DIR TEAM8_FINAL_CSV RANKINGS_DIR OUT_JSON
RANKINGS_DIR = Rustam's 433-user private rankings (candidate_order.jsonl, *_rankings.jsonl)."""
import csv, glob, json, sys
from pathlib import Path
pkg, data, final_csv, rk, out = map(Path, sys.argv[1:6])
sys.path.insert(0, str(pkg / 'far_trans_starter'))
import starter as st
pr = json.loads((pkg / 'protocol.json').read_text())
assets, profiles, history, truth, end, _ = st.load_data(data, pr['cutoff'], pr['horizon_days'])
users = (pkg / 'users.txt').read_text().split()

def read_csv(path, method=None):
    rows = {}
    with open(path, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if method is None or r['method'] == method:
                rows.setdefault(r['user_id'], []).append((int(r['rank']), r['ISIN']))
    return {u: [i for _, i in sorted(v)] for u, v in rows.items()}

def paired(a, b):
    d = [st.ndcg10(a[u], truth.get(u, set())) - st.ndcg10(b[u], truth.get(u, set())) for u in users]
    return {'mean_delta': sum(d) / len(d), 'better': sum(x > 0 for x in d), 'same': sum(x == 0 for x in d), 'worse': sum(x < 0 for x in d)}

final = read_csv(final_csv)
latest = read_csv(pkg / 'reference_metrics' / 'predictions.csv', 'latest_buy')
res = {'team8_final_vs_latest_buy': paired(final, latest),
       'identical_top10_with_latest_buy': sum(final[u] == latest[u] for u in users)}

def load(n):
    return {r['user_id']: r for r in map(json.loads, open(glob.glob(str(rk / '**' / n), recursive=True)[0]))}
cand = {u: r['candidate_ids'] for u, r in load('candidate_order.jsonl').items()}
arms = ('raw_history', 'qwen_summary', 'template_summary', 'structured_history', 'fact_preserving_summary')
rank = {a: load(f'{a}_rankings.jsonl') for a in arms}
def pos(lst, x): return lst.index(x) + 1 if x in lst else None
single, drop, rescue, cases = 0, 0, 0, []
for k, u in enumerate(users, 1):
    inpool = truth.get(u, set()) & set(cand[u])
    if len(inpool) != 1:
        continue
    single += 1
    x = next(iter(inpool))
    valid = not any(rank[a][u]['fallback'] or rank[a][u]['parse_repaired'] for a in ('raw_history', 'qwen_summary'))
    r, s = pos(rank['raw_history'][u]['ranked_ids'], x), pos(rank['qwen_summary'][u]['ranked_ids'], x)
    drop += bool(valid and r and not s)
    rescue += bool(valid and s and not r)
    if valid and r and not s:
        cases.append(k)
res['failure'] = {'users_with_exactly_one_target_in_pool': single,
                  'valid_summary_drops_raw_kept': drop, 'valid_summary_keeps_raw_dropped': rescue,
                  'case_users_txt_lines': cases}
k = cases[0]
u = users[k - 1]
tt = truth[u]
x = next(iter(tt & set(cand[u])))
res['failure']['case'] = {
    'users_txt_line': k, 'targets_in_window': len(tt), 'targets_in_pool': 1,
    'target_bought_before_cutoff': x in history.get(u, {}),
    'out_of_pool_targets_bought_before_cutoff': sum(i in history.get(u, {}) for i in tt - {x}),
    'cbf_rank': pos(cand[u], x), 'cbf_ndcg': st.ndcg10(cand[u][:10], tt),
    'arms': {a: {'rank': pos(rank[a][u]['ranked_ids'], x), 'ndcg': st.ndcg10(rank[a][u]['ranked_ids'], tt),
                 'fallback': rank[a][u]['fallback'], 'parse_repaired': rank[a][u]['parse_repaired']} for a in arms},
    'team8_final': {'rank': pos(final[u], x), 'targets_in_top10': len(set(final[u]) & tt), 'ndcg': st.ndcg10(final[u], tt)}}
Path(out).write_text(json.dumps(res, indent=2) + '\n', encoding='utf-8')
print(json.dumps({k: v for k, v in res.items() if k != 'failure'}, indent=1))
print(json.dumps({k: v for k, v in res['failure'].items() if k not in ('case_users_txt_lines',)}, indent=1))
