"""Team 8 benchmark variants V0-V4: refinements of the starter's Latest buy.

Rule and variants are fixed in BENCH_RULE.md, committed before any development score.
Commands (all paths absolute or relative to the current folder):
  selftest --package-dir P --data-dir D --users-file U
      No scores. Checks V0 equals the starter's latest_buy list for every user at all
      four cutoffs, every variant gives 10 distinct eligible IDs, and the metric on
      synthetic labels. Prints cohort sizes only.
  dev --package-dir P --data-dir D --users-file U --out-dir O
      Three development windows, all variants, selection rule. Writes dev_results.json.
  official --package-dir P --data-dir D --users-file U --variant Vk --out-dir O
      Official cutoff, one variant. Writes predictions.csv and official_run.json.
      Computes no metric: score it with fkn_final_evaluate.py.
Never prints a customer ID.
"""
import argparse
import csv
import hashlib
import json
import sys
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

DEV_CUTOFFS = ('2021-03-01', '2021-05-01', '2021-07-01')
OFFICIAL_CUTOFF = '2021-09-01'
HORIZON_DAYS = 60
RECENT_POP_DAYS = 90
HALF_LIFE_DAYS = 90
VARIANTS = ('V0', 'V1', 'V2', 'V3', 'V4')
K = 10


def load_starter(package_dir):
    sys.path.insert(0, str(Path(package_dir).resolve()))
    from far_trans_starter import starter
    return starter


def ordinal(day):
    return date.fromisoformat(day[:10]).toordinal()


def build_window(starter, data_dir, users_file, cutoff, official):
    assets, profiles, history, truth, end, excluded = starter.load_data(data_dir, cutoff, HORIZON_DAYS)
    listed = [line.strip() for line in Path(users_file).read_text().splitlines() if line.strip()]
    if official:
        users = starter.select_users(profiles, history, 'warm', 0, Path(users_file))
    else:
        # Development cohort: official users with an as-of profile and at least one
        # eligible Buy before this cutoff. Decided from pre-cutoff data only.
        users = [uid for uid in listed if uid in profiles and history.get(uid)]
    eligible = sorted(assets)
    pop = starter.popularity_scores(history, assets)
    events = starter.scan_recent_events(data_dir, cutoff, assets)
    contexts = {uid: {'eligible_asset_ids': eligible} for uid in users}
    starter_recent = starter.recency_rankings(contexts, pop, events)
    c = ordinal(cutoff)
    recent_buyers = defaultdict(set)
    for uid, rows in events.items():
        for stamp, isin, kind in rows:
            if kind == 'Buy' and c - ordinal(stamp) <= RECENT_POP_DAYS:
                recent_buyers[isin].add(uid)
    pop_all = starter.order({i: pop[i] for i in eligible})
    pop_recent = sorted(eligible, key=lambda i: (-len(recent_buyers[i]), -pop[i], i))
    return {'cutoff': cutoff, 'end_exclusive': end, 'users': users, 'listed': len(listed),
            'eligible': eligible, 'history': history, 'truth': truth, 'events': events,
            'pop_all': pop_all, 'pop_recent': pop_recent, 'starter_recent': starter_recent,
            'excluded': excluded}


def fill(prefix, order_ids):
    chosen = list(prefix[:K])
    seen = set(chosen)
    for isin in order_ids:
        if len(chosen) >= K:
            break
        if isin not in seen:
            chosen.append(isin)
            seen.add(isin)
    return chosen


def rank(window, uid, variant):
    allowed = set(window['eligible'])
    c = ordinal(window['cutoff'])
    last, weight = {}, defaultdict(float)
    for stamp, isin, kind in window['events'].get(uid, ()):
        if kind != 'Buy' or isin not in allowed:
            continue
        day = ordinal(stamp)
        last[isin] = max(last.get(isin, day), day)
        weight[isin] += 0.5 ** ((c - day) / HALF_LIFE_DAYS)
    count = window['history'].get(uid, {})
    if variant in ('V0', 'V2'):
        prefix = sorted(last, key=lambda i: (-last[i], i))
    elif variant in ('V1', 'V3'):
        prefix = sorted(last, key=lambda i: (-last[i], -count.get(i, 0), i))
    else:
        prefix = sorted(last, key=lambda i: (-weight[i], -last[i], i))
    filler = window['pop_all'] if variant in ('V0', 'V1') else window['pop_recent']
    return fill(prefix, filler)


def valid(ranking, allowed):
    return len(ranking) == K and len(set(ranking)) == K and all(i in allowed for i in ranking)


def score(starter, window, variant):
    records = []
    allowed = set(window['eligible'])
    for uid in window['users']:
        relevant = window['truth'].get(uid, set()) & allowed
        ranking = rank(window, uid, variant)
        records.append({'ndcg_at_10': starter.ndcg10(ranking, relevant),
                        'relevant_count': len(relevant)})
    return starter.aggregate(records)


def select(results):
    """BENCH_RULE.md: beat V0 on the 3-window mean AND in at least 2 of 3 windows."""
    means = {v: sum(results[c][v]['ndcg_at_10'] for c in DEV_CUTOFFS) / len(DEV_CUTOFFS)
             for v in VARIANTS}
    qualified = [v for v in VARIANTS[1:]
                 if means[v] > means['V0']
                 and sum(results[c][v]['ndcg_at_10'] > results[c]['V0']['ndcg_at_10']
                         for c in DEV_CUTOFFS) >= 2]
    best = max(qualified, key=lambda v: (means[v], -VARIANTS.index(v))) if qualified else 'V0'
    return means, qualified, best


def cmd_selftest(args, starter):
    ok = True
    for cutoff in DEV_CUTOFFS + (OFFICIAL_CUTOFF,):
        window = build_window(starter, args.data_dir, args.users_file, cutoff, cutoff == OFFICIAL_CUTOFF)
        allowed = set(window['eligible'])
        v0_same = all(rank(window, u, 'V0') == window['starter_recent'][u]['latest_buy']
                      for u in window['users'])
        all_valid = all(valid(rank(window, u, v), allowed) for u in window['users'] for v in VARIANTS)
        differs = {v: sum(rank(window, u, v) != rank(window, u, 'V0') for u in window['users'])
                   for v in VARIANTS[1:]}
        ok &= v0_same and all_valid
        print(f"{cutoff}: cohort {len(window['users'])}/{window['listed']} users, "
              f"{len(window['eligible'])} eligible assets, V0==starter latest_buy {v0_same}, "
              f"all variants valid {all_valid}, users whose list differs from V0 {differs}")
    a, b, c = 'A', 'B', 'C'
    metric_ok = (starter.ndcg10([a] + list('DEFGHIJKL'), {a}) == 1.0
                 and starter.ndcg10(list('DEFGHIJKLM'), {a}) == 0.0
                 and starter.ndcg10([], set()) == 0.0
                 and abs(starter.ndcg10(['D', b] + list('EFGHIJKL'), {b, c}) - 0.6309297535714575 / 1.6309297535714575) < 1e-12)
    print(f'metric on synthetic labels correct: {metric_ok}')
    ok &= metric_ok
    print('SELFTEST PASS' if ok else 'SELFTEST FAIL')
    return 0 if ok else 1


def cmd_dev(args, starter):
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    results, cohorts = {}, {}
    for cutoff in DEV_CUTOFFS:
        window = build_window(starter, args.data_dir, args.users_file, cutoff, False)
        cohorts[cutoff] = {'users': len(window['users']), 'listed': window['listed'],
                           'end_exclusive': window['end_exclusive'],
                           'eligible_assets': len(window['eligible'])}
        results[cutoff] = {v: score(starter, window, v) for v in VARIANTS}
    means, qualified, best = select(results)
    print(f"{'variant':<8}" + ''.join(f'{c:>22}' for c in DEV_CUTOFFS) + f"{'3-window mean':>22}")
    for v in VARIANTS:
        print(f'{v:<8}' + ''.join(f"{results[c][v]['ndcg_at_10']:>22.17f}" for c in DEV_CUTOFFS)
              + f'{means[v]:>22.17f}')
    for c in DEV_CUTOFFS:
        print(f"{c}: {cohorts[c]['users']} users, "
              f"{results[c]['V0']['nonempty_truth_users']} with purchases in the window")
    print(f'qualified: {qualified}')
    print(f'SELECTED: {best}')
    json_out = {'rule_file_sha256': hashlib.sha256(Path(args.rule_file).read_bytes()).hexdigest(),
                'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'horizon_days': HORIZON_DAYS, 'cohorts': cohorts, 'results': results,
                'three_window_means': means, 'qualified': qualified, 'selected': best}
    (out / 'dev_results.json').write_text(json.dumps(json_out, indent=2) + '\n', encoding='utf-8')
    return 0


def cmd_official(args, starter):
    if args.variant not in VARIANTS:
        raise SystemExit(f'unknown variant {args.variant}')
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    window = build_window(starter, args.data_dir, args.users_file, OFFICIAL_CUTOFF, True)
    allowed = set(window['eligible'])
    method = f'team8_{args.variant.lower()}'
    rows = 0
    with (out / 'predictions.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['method', 'user_id', 'rank', 'ISIN'])
        for uid in window['users']:
            ranking = rank(window, uid, args.variant)
            if not valid(ranking, allowed):
                raise SystemExit('invalid ranking produced; stopping')
            for position, isin in enumerate(ranking, 1):
                writer.writerow([method, uid, position, isin])
                rows += 1
    seconds = time.perf_counter() - start
    info = {'method': method, 'variant': args.variant, 'cutoff': OFFICIAL_CUTOFF,
            'users': len(window['users']), 'data_rows': rows, 'eligible_assets': len(allowed),
            'generation_seconds_load_rank_write': seconds, 'training_seconds': 0,
            'fallbacks': 0, 'invalid_outputs': 0,
            'predictions_sha256': hashlib.sha256((out / 'predictions.csv').read_bytes()).hexdigest(),
            'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out / 'official_run.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(info, indent=2))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['selftest', 'dev', 'official'])
    p.add_argument('--package-dir', type=Path, required=True)
    p.add_argument('--data-dir', type=Path, required=True)
    p.add_argument('--users-file', type=Path, required=True)
    p.add_argument('--out-dir', type=Path)
    p.add_argument('--rule-file', type=Path)
    p.add_argument('--variant')
    args = p.parse_args()
    starter = load_starter(args.package_dir)
    if args.command == 'selftest':
        return cmd_selftest(args, starter)
    if args.out_dir is None:
        p.error('--out-dir is required')
    if args.command == 'dev':
        if args.rule_file is None:
            p.error('--rule-file is required for dev')
        return cmd_dev(args, starter)
    return cmd_official(args, starter)


if __name__ == '__main__':
    sys.exit(main())
