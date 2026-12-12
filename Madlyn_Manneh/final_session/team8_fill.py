"""Team 8 final: V4's repeat part fixed, the remaining slots filled by different methods.

Rule and candidates are fixed in FILL_RULE.md, committed before any development score.
Commands:
  selftest --package-dir P --data-dir D --bench-dir B
      No development or official score. Checks that weighted+recentpop equals the
      committed V4 (bench_variants.py in B) for every user at every cutoff, that the
      development-cohort function reproduces the official 433-user list at 2021-09-01
      (prints only the count and True/False), and that every list is valid.
  dev --package-dir P --data-dir D --rule-file R --out-dir O
      Development cohorts at 2021-03-01, 2021-05-01, 2021-07-01; all variants; the rule.
  official --package-dir P --data-dir D --prefix X --cap N --fill Y --method NAME --out-dir O
      The official 433 users (users.txt in P); writes predictions.csv and run.json.
      Computes no metric: score it with fkn_final_evaluate.py.
Never prints a customer ID.
"""
import argparse
import csv
import hashlib
import json
import math
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

DEV_CUTOFFS = ('2021-03-01', '2021-05-01', '2021-07-01')
OFFICIAL_CUTOFF = '2021-09-01'
HORIZON = 60
K = 10
RECENT_POP_DAYS = 90
HALF_LIFE = 90
MIN_DISTINCT_EVAL_BUYS = 3
PREFIXES = ('weighted', 'count', 'recency')
FILLS = ('recentpop', 'itemcf', 'p3', 'tfidf')
CAPS = (10, 7, 5)
CANDIDATES = [('weighted', cap, f) for cap in CAPS for f in FILLS]
ABLATIONS = [('count', 10, 'recentpop'), ('recency', 10, 'recentpop')]


def load_modules(package_dir):
    package_dir = Path(package_dir).resolve()
    sys.path.insert(0, str(package_dir / 'far_trans_llm_baselines'))
    sys.path.insert(0, str(package_dir))
    from far_trans_starter import starter
    import encoder
    return starter, encoder


def day(stamp):
    return date.fromisoformat(stamp[:10]).toordinal()


def months_before(cutoff, n):
    d = date.fromisoformat(cutoff)
    m = d.month - n
    y = d.year
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, d.day).toordinal()


class Window:
    def __init__(self, starter, encoder, data_dir, cutoff):
        self.cutoff = cutoff
        c = day(cutoff)
        (self.assets, self.profiles, self.history, self.truth,
         self.end, _) = starter.load_data(Path(data_dir), cutoff, HORIZON)
        self.eligible = sorted(self.assets)
        allowed = set(self.eligible)
        self.events = starter.scan_recent_events(Path(data_dir), cutoff, self.assets)
        pop = starter.popularity_scores(self.history, self.assets)
        recent = defaultdict(set)
        self.recent_buyer = set()
        start3 = months_before(cutoff, 3)
        for uid, rows in self.events.items():
            for stamp, isin, kind in rows:
                if kind != 'Buy' or isin not in allowed:
                    continue
                d = day(stamp)
                if c - d <= RECENT_POP_DAYS:
                    recent[isin].add(uid)
                if d >= start3:
                    self.recent_buyer.add(uid)
        self.pop_recent = sorted(self.eligible, key=lambda i: (-len(recent[i]), -pop[i], i))
        self.recent_rank = {i: n for n, i in enumerate(self.pop_recent)}
        # Item-item statistics over all customers' Buy history before the cutoff.
        users_of = defaultdict(set)
        assets_of = {}
        for uid, counts in self.history.items():
            items = {i for i in counts if i in allowed}
            if items:
                assets_of[uid] = items
                for i in items:
                    users_of[i].add(uid)
        co = defaultdict(Counter)
        p3 = defaultdict(lambda: defaultdict(float))
        for uid, items in assets_of.items():
            w = 1.0 / len(items)
            for i in items:
                for j in items:
                    if i != j:
                        co[i][j] += 1
                    p3[i][j] += w
        self.cf = {i: {j: n / math.sqrt(len(users_of[i]) * len(users_of[j])) for j, n in row.items()}
                   for i, row in co.items()}
        self.p3 = {i: {j: v / len(users_of[i]) for j, v in row.items()} for i, row in p3.items()}
        self.assets_of = assets_of
        documents = {i: encoder.source_text(self.assets[i]) for i in self.eligible}
        self.tfidf_vectors = encoder.tfidf(documents)
        self.encoder = encoder

    def cohort(self):
        """Official selection rule: as-of profile, a Buy in the 3 months before the cutoff,
        at least 3 distinct eligible Buy ISINs in the 60-day window."""
        allowed = set(self.eligible)
        return sorted(u for u in self.truth
                      if u in self.profiles and u in self.recent_buyer
                      and len(self.truth[u] & allowed) >= MIN_DISTINCT_EVAL_BUYS)

    def prefix(self, uid, kind):
        allowed = set(self.eligible)
        c = day(self.cutoff)
        last, weight, count = {}, defaultdict(float), Counter()
        for stamp, isin, k in self.events.get(uid, ()):
            if k != 'Buy' or isin not in allowed:
                continue
            d = day(stamp)
            last[isin] = max(last.get(isin, d), d)
            weight[isin] += 0.5 ** ((c - d) / HALF_LIFE)
            count[isin] += 1
        if kind == 'weighted':
            return sorted(last, key=lambda i: (-weight[i], -last[i], i))
        if kind == 'count':
            return sorted(last, key=lambda i: (-count[i], -last[i], i))
        return sorted(last, key=lambda i: (-last[i], i))

    def fill_scores(self, uid, kind):
        if kind == 'recentpop':
            return {}
        if kind == 'tfidf':
            return self.encoder.history_scores(self.history.get(uid, {}), self.tfidf_vectors)
        table = self.cf if kind == 'itemcf' else self.p3
        items = self.assets_of.get(uid, set())
        scores = defaultdict(float)
        w = 1.0 / len(items) if items else 0.0
        for i in items:
            for j, v in table.get(i, {}).items():
                scores[j] += w * v
        return scores

    def rank(self, uid, prefix_kind, fill_kind, cap=K):
        chosen = self.prefix(uid, prefix_kind)[:cap]
        if len(chosen) < K:
            seen = set(chosen)
            scores = self.fill_scores(uid, fill_kind)
            rest = sorted((i for i in self.eligible if i not in seen),
                          key=lambda i: (-scores.get(i, 0.0), self.recent_rank[i]))
            chosen += rest[:K - len(chosen)]
        return chosen


def valid(ranking, allowed):
    return len(ranking) == K and len(set(ranking)) == K and all(i in allowed for i in ranking)


def name(p, cap, f):
    return f'{p}+cap{cap}+{f}'


def score(starter, window, users, prefix_kind, cap, fill_kind):
    allowed = set(window.eligible)
    recs = [{'ndcg_at_10': starter.ndcg10(window.rank(u, prefix_kind, fill_kind, cap),
                                         window.truth.get(u, set()) & allowed),
             'relevant_count': len(window.truth.get(u, set()) & allowed)} for u in users]
    return starter.aggregate(recs)


def select(results):
    """FILL_RULE.md: a candidate replaces V4 (weighted+cap10+recentpop) only if its 3-window
    mean is higher AND it is higher in at least 2 of 3 windows; then the highest mean;
    exact ties go to the candidate listed first."""
    order = [name(*c) for c in CANDIDATES]
    means = {n: sum(results[c][n]['ndcg_at_10'] for c in DEV_CUTOFFS) / 3 for n in order}
    base = order[0]
    qualified = [n for n in order[1:]
                 if means[n] > means[base]
                 and sum(results[c][n]['ndcg_at_10'] > results[c][base]['ndcg_at_10']
                         for c in DEV_CUTOFFS) >= 2]
    best = max(qualified, key=lambda v: (means[v], -order.index(v))) if qualified else base
    return means, qualified, best


def cmd_selftest(args, starter, encoder):
    sys.path.insert(0, str(Path(args.bench_dir).resolve()))
    import bench_variants as b
    official_users = Path(args.package_dir, 'users.txt').read_text().split()
    ok = True
    for cutoff in DEV_CUTOFFS + (OFFICIAL_CUTOFF,):
        w = Window(starter, encoder, args.data_dir, cutoff)
        users = official_users if cutoff == OFFICIAL_CUTOFF else w.cohort()
        bw = b.build_window(starter, Path(args.data_dir), Path(args.package_dir, 'users.txt'), cutoff,
                            cutoff == OFFICIAL_CUTOFF)
        bw['users'] = users
        allowed = set(w.eligible)
        same_v4 = all(w.rank(u, 'weighted', 'recentpop') == b.rank(bw, u, 'V4') for u in users)
        all_valid = all(valid(w.rank(u, p, f, cap), allowed) for u in users for p, cap, f in CANDIDATES + ABLATIONS)
        prefix_full = sum(len(w.prefix(u, 'weighted')) >= K for u in users)
        line = (f'{cutoff}: {len(users)} users, {len(w.eligible)} eligible assets, '
                f'weighted+recentpop==committed V4 {same_v4}, all variants valid {all_valid}, '
                f'users whose 10 slots are all repeats {prefix_full}')
        if cutoff == OFFICIAL_CUTOFF:
            rebuilt = w.cohort()
            line += f', cohort rule reproduces users.txt {sorted(rebuilt) == sorted(official_users)}'
            ok &= sorted(rebuilt) == sorted(official_users)
        print(line)
        ok &= same_v4 and all_valid
    print('SELFTEST PASS' if ok else 'SELFTEST FAIL')
    return 0 if ok else 1


def cmd_dev(args, starter, encoder):
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    results, cohorts = {}, {}
    for cutoff in DEV_CUTOFFS:
        w = Window(starter, encoder, args.data_dir, cutoff)
        users = w.cohort()
        cohorts[cutoff] = {'users': len(users), 'end_exclusive': w.end, 'eligible_assets': len(w.eligible)}
        results[cutoff] = {name(p, cap, f): score(starter, w, users, p, cap, f) for p, cap, f in CANDIDATES + ABLATIONS}
    means, qualified, best = select(results)
    names = [name(*c) for c in CANDIDATES + ABLATIONS]
    print(f"{'variant':<28}" + ''.join(f'{c:>14}' for c in DEV_CUTOFFS) + f"{'mean':>14}")
    for n in names:
        m = sum(results[c][n]['ndcg_at_10'] for c in DEV_CUTOFFS) / 3
        print(f'{n:<28}' + ''.join(f"{results[c][n]['ndcg_at_10']:>14.6f}" for c in DEV_CUTOFFS) + f'{m:>14.6f}')
    for c in DEV_CUTOFFS:
        print(f"{c}: {cohorts[c]['users']} users")
    print(f'qualified: {qualified}')
    print(f'SELECTED: {best}')
    (out / 'dev_results.json').write_text(json.dumps({
        'rule_file_sha256': hashlib.sha256(Path(args.rule_file).read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'cohorts': cohorts, 'results': results, 'candidate_means': means,
        'qualified': qualified, 'selected': best}, indent=2) + '\n', encoding='utf-8')
    return 0


def cmd_official(args, starter, encoder):
    if args.prefix not in PREFIXES or args.fill not in FILLS or args.cap not in CAPS:
        raise SystemExit('unknown prefix, cap or fill')
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    w = Window(starter, encoder, args.data_dir, OFFICIAL_CUTOFF)
    users = Path(args.package_dir, 'users.txt').read_text().split()
    allowed = set(w.eligible)
    rows = 0
    with (out / 'predictions.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['method', 'user_id', 'rank', 'ISIN'])
        for u in users:
            ranking = w.rank(u, args.prefix, args.fill, args.cap)
            if not valid(ranking, allowed):
                raise SystemExit('invalid ranking produced; stopping')
            for n, isin in enumerate(ranking, 1):
                writer.writerow([args.method, u, n, isin])
                rows += 1
    seconds = time.perf_counter() - started
    info = {'method': args.method, 'prefix': args.prefix, 'cap': args.cap, 'fill': args.fill, 'cutoff': OFFICIAL_CUTOFF,
            'users': len(users), 'data_rows': rows, 'generation_seconds_load_rank_write': seconds,
            'training_seconds': 0, 'fallbacks': 0, 'invalid_outputs': 0,
            'predictions_sha256': hashlib.sha256((out / 'predictions.csv').read_bytes()).hexdigest(),
            'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out / 'run.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(info, indent=2))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['selftest', 'dev', 'official'])
    p.add_argument('--package-dir', required=True)
    p.add_argument('--data-dir', required=True)
    p.add_argument('--bench-dir')
    p.add_argument('--rule-file')
    p.add_argument('--out-dir')
    p.add_argument('--prefix', default='weighted')
    p.add_argument('--fill', default='recentpop')
    p.add_argument('--cap', type=int, default=10)
    p.add_argument('--method', default='team8_final')
    a = p.parse_args()
    starter, encoder = load_modules(a.package_dir)
    if a.command == 'selftest':
        return cmd_selftest(a, starter, encoder)
    if a.command == 'dev':
        return cmd_dev(a, starter, encoder)
    return cmd_official(a, starter, encoder)


if __name__ == '__main__':
    sys.exit(main())
