"""Paired comparison of the submitted method V4 with Latest buy (V0) on the official set.

Usage: python v4_vs_latest_buy.py <session4_dir> <package_dir> <data_dir> <out_json>
Uses the committed bench_variants.py in <session4_dir>. Descriptive only, no tests.
Writes aggregate counts only. Never prints a customer ID.
"""
import hashlib
import json
import sys
from pathlib import Path


def main():
    s4, package, data, out = (Path(a).resolve() for a in sys.argv[1:5])
    sys.path.insert(0, str(s4))
    import bench_variants as b
    starter = b.load_starter(package)
    window = b.build_window(starter, data, package / 'users.txt', b.OFFICIAL_CUTOFF, True)
    allowed = set(window['eligible'])
    better = same = worse = identical = 0
    delta_all = delta_buyers = 0.0
    buyers = 0
    for uid in window['users']:
        relevant = window['truth'].get(uid, set()) & allowed
        v4, v0 = b.rank(window, uid, 'V4'), b.rank(window, uid, 'V0')
        identical += v4 == v0
        d = starter.ndcg10(v4, relevant) - starter.ndcg10(v0, relevant)
        delta_all += d
        if relevant:
            buyers += 1
            delta_buyers += d
            better += d > 0
            same += d == 0
            worse += d < 0
    users = len(window['users'])
    result = {
        'comparison': 'V4 (team8_v4) minus V0 (Latest buy), official set, cutoff 2021-09-01, 60 days',
        'users': users, 'buyers': buyers,
        'mean_delta_all': delta_all / users, 'mean_delta_buyers': delta_buyers / buyers,
        'buyers_better': better, 'buyers_same': same, 'buyers_worse': worse,
        'identical_ordered_top10_all_users': identical,
        'bench_variants_sha256': hashlib.sha256((s4 / 'bench_variants.py').read_bytes()).hexdigest(),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
