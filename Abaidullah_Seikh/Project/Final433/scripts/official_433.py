"""Frozen V2 comparison. No model calls or significance tests; private rows stay in outputs."""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SESSION = ROOT.parent.parent / 'Session 3'
DATA = ROOT.parent.parent / 'Session 1' / 'FAR-Trans'
SOURCE = ROOT / 'Rustam' / 'rankings_433'
OUT = ROOT / 'outputs'
RUN = OUT / 'official_all_cand'
sys.path.insert(0, str(SESSION))
sys.path.insert(0, str(SESSION / 'scripts'))
import starter


def load(path):
    return json.loads(path.read_text())


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def write_json(path, obj, exclusive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x' if exclusive else 'w') as stream:
        json.dump(obj, stream, indent=2, allow_nan=False)
        stream.write('\n')


def snapshot():
    paths = list(SOURCE.glob('*')) + [ROOT / 'Rustam' / 'official_summary.json',
        SESSION / 'starter.py', SESSION / 'scripts' / 'hw3_repeat_first.py',
        SESSION / 'scripts' / 'hw3_paired_analysis.py']
    paths += [DATA / name for name in load(RUN / 'protocol.json')['source_sha256']]
    return {str(p): sha(p) for p in paths if p.is_file()}


def score_cli(label, response_rows):
    """Only protocol_hash is adapted; source response content is never repaired."""
    protocol = load(RUN / 'protocol.json')
    destination = OUT / 'official_scores' / label
    check(not destination.exists(), 'Scoring output already exists; refusing overwrite')
    response = OUT / 'official_responses' / (label + '.jsonl')
    response.parent.mkdir(parents=True, exist_ok=True)
    with response.open('x') as stream:
        for original in response_rows:
            adapted = dict(original, protocol_hash=protocol['protocol_hash'])
            check({k: v for k, v in adapted.items() if k != 'protocol_hash'} ==
                  {k: v for k, v in original.items() if k != 'protocol_hash'},
                  'Response adaptation changed ranking content')
            stream.write(json.dumps(adapted) + '\n')
    command = [sys.executable, str(SESSION / 'starter.py'), 'run',
        '--data-dir', str(DATA), '--users-file', str(SOURCE / 'users.txt'),
        '--cutoff', '2021-09-01', '--horizon-days', '60', '--candidate-count', '785',
        '--output-dir', str(destination), '--stage', 'ranker',
        '--responses', str(response), '--on-invalid', 'error']
    log = OUT / (label + '_strict_scoring.log')
    with log.open('x') as stream:
        completed = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
            env=dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1'))
    check(completed.returncode == 0, 'Strict scoring failed; private log retained under outputs')
    check(load(destination / 'protocol.json') == protocol, 'Scoring protocol mismatch')
    metrics = load(destination / 'metrics.json')
    check(not metrics['custom_failures'], 'Strict scoring reported invalid outputs')
    return metrics['methods']['custom']


def gates():
    before = snapshot()
    check(sha(SESSION / 'starter.py') ==
          'c19b21adeb824737d09835fb5b8818e2d310fee83e5af909eaf8897ea1705b24', 'Starter hash mismatch')
    p = load(RUN / 'protocol.json')
    p50 = load(OUT / 'official_50' / 'protocol.json')
    supplied = load(SOURCE / 'starter_protocol.json')
    prepared = load(SOURCE / 'prepared.json')
    summary = load(ROOT / 'Rustam' / 'official_summary.json')
    users = (SOURCE / 'users.txt').read_text().splitlines()
    frozen = {r['user_id']: r['candidate_ids'] for r in rows(SOURCE / 'candidate_order.jsonl')}
    mismatch = set()
    counts = {'ordered_match': 0, 'same_set_different_order': 0, 'different_set': 0}
    for context in rows(OUT / 'official_50' / 'contexts.jsonl'):
        uid = context['user_id']
        reconstructed = [a['id'] for a in context['candidate_assets']]
        kind = ('ordered_match' if reconstructed == frozen[uid] else
                'same_set_different_order' if set(reconstructed) == set(frozen[uid]) else 'different_set')
        counts[kind] += 1
        if kind != 'ordered_match':
            mismatch.add(uid)
    base = load(RUN / 'metrics.json')['methods']
    checks = {
        'official_50_protocol_hash_equal': p50['protocol_hash'] == supplied['protocol_hash'],
        'official_50_protocol_no_differing_fields': p50 == supplied,
        'eligible_assets_785': len(p['eligible_assets']) == 785,
        'buyers_71': all(m['nonempty_truth_users'] == 71 for m in base.values()),
        'users_same_order': p['users'] == p50['users'] == users,
        'frozen_candidates_50_distinct_per_user': set(frozen) == set(users) and
            all(len(v) == len(set(v)) == 50 for v in frozen.values()),
        'four_baselines_match_all_and_buyers_4dp': all(
            round(m[k], 4) == round(summary['metrics'][name][k], 4)
            for name, m in base.items() for k in ('ndcg_at_10', 'ndcg_at_10_nonempty')),
    }
    report = {'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'python_version': platform.python_version(), 'rustam_python_version': '3.11.5',
        'gates': checks, 'candidate_order_diagnostics': counts,
        'pipeline_hash_not_a_gate': prepared['protocol_sha256'],
        'official_50_protocol_hash': p50['protocol_hash'],
        'official_785_protocol_hash': p['protocol_hash'],
        'baseline_metrics': base, 'arm_metrics': {}, 'response_adaptation':
        'Private copies change protocol_hash only; all other fields verified identical.'}
    check(all(checks.values()), 'Pre-scoring gate failed')
    for arm, name in [('A', 'structured_history'), ('C', 'fact_preserving_summary')]:
        response_rows = rows(SOURCE / (name + '_rankings.jsonl'))
        check([r['user_id'] for r in response_rows] == users, 'Source arm user order mismatch')
        check(all(r['protocol_hash'] == supplied['protocol_hash'] for r in response_rows),
              'Source arm protocol mismatch')
        metrics = score_cli(arm, response_rows)
        report['arm_metrics'][arm] = metrics
        checks[arm + '_matches_all_and_buyers_4dp'] = all(
            round(metrics[k], 4) == round(summary['metrics'][name][k], 4)
            for k in ('ndcg_at_10', 'ndcg_at_10_nonempty'))
        write_json(OUT / 'official_gate_checks.json', report)
        print(arm + '_matches_all_and_buyers_4dp', checks[arm + '_matches_all_and_buyers_4dp'], flush=True)
        check(checks[arm + '_matches_all_and_buyers_4dp'], 'Gate 5 score mismatch; stop')
    check(before == snapshot(), 'Protected file changed')
    report['protected_files_unchanged'] = True
    write_json(OUT / 'official_gate_checks.json', report)
    print(json.dumps(report, indent=2), flush=True)


def paired(left, right, selected):
    return {'improved': sum(left[u] > right[u] for u in selected),
            'unchanged': sum(left[u] == right[u] for u in selected),
            'worsened': sum(left[u] < right[u] for u in selected)}


def aggregate(scores, selected, truth):
    buyers = [u for u in selected if truth[u]]
    return {'users': len(selected), 'buyers': len(buyers),
        'ndcg_at_10': sum(scores[u] for u in selected) / len(selected) if selected else None,
        'ndcg_at_10_nonempty': sum(scores[u] for u in buyers) / len(buyers) if buyers else None}


def finish():
    before = snapshot()
    report = load(OUT / 'official_gate_checks.json')
    check(all(report['gates'].values()), 'Required gates not passed')
    rule_path = SESSION / 'scripts' / 'hw3_repeat_first.py'
    check(sha(rule_path) == 'e1401a71475dcd50c0db56f01284f0086e76a6d12f1e0d9846c1a088a067c437',
          'Rule source hash mismatch')
    spec = importlib.util.spec_from_file_location('frozen_repeat_rule', rule_path)
    rule = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rule)
    protocol = load(RUN / 'protocol.json')
    users = protocol['users']
    contexts = {c['user_id']: c for c in rows(RUN / 'contexts.jsonl')}
    frozen = {r['user_id']: r['candidate_ids'] for r in rows(SOURCE / 'candidate_order.jsonl')}
    p50_contexts = rows(OUT / 'official_50' / 'contexts.jsonl')
    nonmatching = {c['user_id'] for c in p50_contexts
                  if [a['id'] for a in c['candidate_assets']] != frozen[c['user_id']]}
    assets, _, history, future, end, _ = starter.load_data(DATA, protocol['cutoff'], 60)
    check(sorted(assets) == protocol['eligible_assets'] and end == protocol['end_exclusive'],
          'Reconstructed data protocol mismatch')
    events = starter.scan_recent_events(DATA, protocol['cutoff'], assets)
    latest = {}
    for uid in users:
        check({a['id']: a['buy_count'] for a in contexts[uid]['history']} == dict(history.get(uid, {})),
              'History mismatch')
        last = {}
        for timestamp, isin, kind in events.get(uid, []):
            check(timestamp < protocol['cutoff'], 'Future event in rule input')
            if kind == 'Buy':
                last[isin] = max(last.get(isin, timestamp), timestamp)
        latest[uid] = last
    truth = {u: future.get(u, set()) & set(contexts[u]['eligible_asset_ids']) for u in users}
    buyers = [u for u in users if truth[u]]
    check(len(buyers) == 71, 'Buyer count mismatch')
    rankings = {}
    provenance = {}
    for arm, name in [('A', 'structured_history'), ('C', 'fact_preserving_summary')]:
        response_rows = rows(SOURCE / (name + '_rankings.jsonl'))
        check([r['user_id'] for r in response_rows] == users, 'Arm user order mismatch')
        rankings[arm] = {r['user_id']: starter.validate_ranking(r['ranked_ids'], frozen[r['user_id']])
                         for r in response_rows}
        check(all(not r['fallback'] or r['ranked_ids'] == frozen[r['user_id']][:10]
                  for r in response_rows), 'Supplied fallback not equal frozen CBF top ten')
        provenance[arm] = {'invalid_saved_rankings': 0,
            'supplied_fallbacks': sum(bool(r['fallback']) for r in response_rows),
            'supplied_parse_repairs': sum(bool(r['parse_repaired']) for r in response_rows),
            'supplied_context_limit_errors': sum(bool(r['context_limit_error']) for r in response_rows)}
    with (RUN / 'predictions.csv').open() as stream:
        for r in csv.DictReader(stream):
            rankings.setdefault(r['method'], {}).setdefault(r['user_id'], []).append(r['ISIN'])
    restricted, full = {}, {}
    for uid in users:
        context = contexts[uid]
        by_id = {a['id']: a for a in context['candidate_assets']}
        authoritative = frozen[uid]
        remainder = [a['id'] for a in context['candidate_assets'] if a['id'] not in set(authoritative)]
        restricted[uid] = dict(context, candidate_assets=[by_id[i] for i in authoritative])
        full[uid] = dict(context, candidate_assets=[by_id[i] for i in authoritative + remainder])
    rule_seconds = {}
    for name, arm, scope in [('A+R', 'A', restricted), ('C+R', 'C', restricted),
                              ('B1', 'A', full), ('C+R-all', 'C', full),
                              ('CBF+R-all', 'cbf', full)]:
        start = time.perf_counter()
        rankings[name] = {u: rule.repeat_first(scope[u], rankings[arm][u], latest[u], 'V2') for u in users}
        rule_seconds[name] = time.perf_counter() - start
    # Fill means non-repeat completion after model/frozen candidates, not a promoted
    # historical Buy whose asset is outside the frozen pool.
    fill_users = {u for u in users if any(i not in history.get(u, {}) and
                  i not in set(rankings['A'][u] + frozen[u]) for i in rankings['B1'][u])}
    check(all(starter.validate_ranking(rankings['B1'][u], contexts[u]['eligible_asset_ids'])
              for u in users), 'B1 validation failed')
    for name in ('A+R', 'C+R', 'B1', 'C+R-all', 'CBF+R-all'):
        response = [{'user_id': u, 'stage': 'ranker', 'protocol_hash': protocol['protocol_hash'],
                     'ranked_ids': rankings[name][u]} for u in users]
        report['arm_metrics'][name] = score_cli(name, response)
    scores = {name: {u: starter.ndcg10(ranking[u], truth[u]) for u in users}
              for name, ranking in rankings.items()}
    for name, m in report['arm_metrics'].items():
        computed = aggregate(scores[name], users, truth)
        check(all(abs(computed[k] - m[k]) < 1e-14
                  for k in ('ndcg_at_10', 'ndcg_at_10_nonempty')), 'CLI score cross-check failed')
    summary = load(ROOT / 'Rustam' / 'official_summary.json')
    check(all(round(aggregate(scores['Ranker'], users, truth)[k], 4) ==
              round(summary['metrics']['course_ranker'][k], 4)
              for k in ('ndcg_at_10', 'ndcg_at_10_nonempty')), 'Ranker summary cross-check failed')
    timing = load(SOURCE / 'stage_timings.json')
    gen = {'A': timing['structured_history']['wall_seconds'],
           'C': timing['fact_preserving_summary_generation']['wall_seconds'] +
                timing['fact_preserving_summary']['wall_seconds'],
           'raw': timing['raw_history']['wall_seconds'],
           'Ranker': timing['course_ranker']['wall_seconds']}
    methods = {}
    for name in rankings:
        arm = {'A+R': 'A', 'B1': 'A', 'C+R': 'C', 'C+R-all': 'C'}.get(name, name)
        methods[name] = dict(aggregate(scores[name], users, truth),
            generation_seconds=gen.get(arm), rule_seconds=rule_seconds.get(name, 0.0),
            **provenance.get(arm, {'invalid_saved_rankings': 0, 'supplied_fallbacks': 0}))
    pair_specs = [('A+R', 'A'), ('C+R', 'C'), ('B1', 'A'), ('C+R-all', 'C'),
                  ('B1', 'CBF+R-all'), ('B1', 'latest_buy')]
    pairs = {left + ' vs ' + right: paired(scores[left], scores[right], buyers)
             for left, right in pair_specs}
    repeats = {u: truth[u] & set(history.get(u, {})) for u in buyers}
    coverage = {
        'buyers': len(buyers), 'repeat_buyers': sum(bool(v) for v in repeats.values()),
        'repeat_buyers_with_repeat_in_frozen50': sum(bool(v & set(frozen[u])) for u, v in repeats.items()),
        'repeat_user_asset_pairs': sum(len(v) for v in repeats.values()),
        'repeat_user_asset_pairs_in_frozen50': sum(len(v & set(frozen[u])) for u, v in repeats.items()),
        'distinct_repeat_assets': len(set().union(*repeats.values())),
        'distinct_repeat_assets_reachable_for_at_least_one_repeat_buyer':
            len(set().union(*(v & set(frozen[u]) for u, v in repeats.items()))),
    }
    cohorts = {}
    development = set()
    for label, folder, userfile in [
        ('main_200', 'baseline_200', None),
        ('block_201_300', 'block_201_300', 'block_201_300_users.txt'),
        ('block_301_400', 'block_301_400', 'block_301_400_users.txt')]:
        dp = load(SESSION / 'outputs' / folder / 'protocol.json')
        cohort = ({c['user_id'] for c in rows(SESSION / 'outputs' / folder / 'contexts.jsonl')}
                  if userfile is None else set((SESSION / 'cohorts' / userfile).read_text().splitlines()))
        check(cohort == set(dp['users']), 'Development cohort and protocol users differ')
        horizon = (date.fromisoformat(dp['end_exclusive']) - date.fromisoformat(dp['cutoff'])).days
        cohorts[label] = {'users': len(cohort), 'official_overlap': len(set(users) & cohort),
            'cutoff': dp['cutoff'], 'horizon_days': horizon,
            'same_cutoff': dp['cutoff'] == protocol['cutoff'], 'same_horizon': horizon == 60,
            'same_cutoff_and_horizon': dp['cutoff'] == protocol['cutoff'] and horizon == 60}
        development |= cohort
    clean = [u for u in users if u not in development]
    clean_buyers = [u for u in clean if truth[u]]
    clean_report = {'label': 'clean comparison', 'users': len(clean), 'buyers': len(clean_buyers),
        'exclusion': 'Union of all three development cohorts',
        'methods': {name: aggregate(scores[name], clean, truth)
                    for name in ('B1', 'latest_buy', 'C+R-all')},
        'paired_B1_vs_latest_buy': paired(scores['B1'], scores['latest_buy'], clean_buyers)}
    clean_report['methods']['A+R-all'] = dict(clean_report['methods']['B1'])
    prediction_dir = OUT / 'predictions'
    prediction_dir.mkdir(exist_ok=True)
    for name in ('A', 'C', 'A+R', 'C+R', 'B1', 'C+R-all', 'CBF+R-all',
                 'cbf', 'latest_buy', 'latest_buy_or_sell', 'popularity'):
        with (prediction_dir / (name + '.csv')).open('x', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['method', 'user_id', 'rank', 'ISIN'])
            for u in users:
                starter.validate_ranking(rankings[name][u], contexts[u]['eligible_asset_ids'])
                writer.writerows((name, u, n, isin) for n, isin in enumerate(rankings[name][u], 1))
    report.update({'status': 'completed_fixed_comparison', 'comparison_only': True,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'plan_sha256': sha(ROOT / 'PLAN_OFFICIAL_COMPARISON.md'),
        'rule_source_sha256': sha(rule_path), 'implementation_sha256': sha(Path(__file__)),
        'methods': methods, 'method_aliases': {'A+R-all': 'B1'}, 'paired_buyers': pairs,
        'repeat_coverage': coverage, 'development_cohorts': cohorts,
        'development_union_official_overlap': len(set(users) & development),
        'clean_comparison': clean_report,
        'B1_cbf_fill_users': len(fill_users),
        'B1_cbf_fill_users_among_candidate_nonmatches': len(fill_users & nonmatching),
        'B1_format_validated_by_starter': True, 'prediction_rows_per_method': 5000,
        'evaluator': 'not run, evaluator not on this machine',
        'models_run': False, 'significance_tests_run': False,
        'paired_equality': 'Exact equality of starter ndcg10 scores; no tolerance or test',
        'timing_scope': 'Rule calls only over 500 users; excludes data/context preparation and scoring'})
    check(before == snapshot(), 'Protected inputs changed')
    report['protected_files_unchanged'] = True
    report['protected_file_count'] = len(before)
    save_report(report)


def save_report(report):
    lines = ['# Official repeat-first comparison', '',
        '**Comparison only, not the team submission. Fixed V2; no official-score tuning.**', '',
        '## Protocol and scoring gates', '']
    lines += [f'- {key}: **{value}**' for key, value in report['gates'].items()]
    lines += ['', f'Python: **{report["python_version"]}**; Rustam: **3.11.5**.',
        'Authoritative candidates: Rustam frozen top 50. Reconstruction differences are informational.',
        'Candidate diagnostics: ' + json.dumps(report['candidate_order_diagnostics']) + '.',
        'Gate 5 used strict starter CLI scoring with unchanged rankings and outputs-only protocol-hash adaptation.',
        'Pipeline hash (not a gate): `' + report['pipeline_hash_not_a_gate'] + '`.', '',
        '## Results', '',
        '| Method | All 500 nDCG@10 | 71 buyers nDCG@10 | Invalid saved | Supplied fallbacks | Generation s | Rule s |',
        '|---|---:|---:|---:|---:|---:|---:|']
    display = ['A', 'C', 'raw', 'A+R', 'C+R', 'B1', 'C+R-all',
               'latest_buy', 'latest_buy_or_sell', 'popularity', 'cbf', 'Ranker']
    for name in display:
        m = report['methods'][name]
        generation = 'n/a' if m['generation_seconds'] is None else f'{m["generation_seconds"]:.6f}'
        lines.append(f'| {name} | {m["ndcg_at_10"]:.4f} | {m["ndcg_at_10_nonempty"]:.4f} | '
                     f'{m["invalid_saved_rankings"]} | {m["supplied_fallbacks"]} | {generation} | '
                     f'{m["rule_seconds"]:.6f} |')
    lines += ['', 'B1 = A+R-all. Generation time is recorded source-arm time; C includes summary generation',
        'and ranking. No generation was run here. Supplied fallbacks are already valid CBF rankings;',
        'invalid saved counts describe validation of supplied rankings, not unrecoverable model text.', '',
        '## Paired counts among buyers', '', '| Comparison | Improved | Unchanged | Worsened |',
        '|---|---:|---:|---:|']
    for name, p in report['paired_buyers'].items():
        lines.append(f'| {name} | {p["improved"]} | {p["unchanged"]} | {p["worsened"]} |')
    lines += ['', '## Repeat coverage', '']
    lines += [f'- {k}: **{v}**' for k, v in report['repeat_coverage'].items()]
    lines += ['', 'Asset coverage is primarily counted as distinct user–asset pairs, because each user',
        'has a different frozen pool. Global distinct-asset counts are separately labeled.',
        f'B1 top-10 CBF-fill users: **{report["B1_cbf_fill_users"]}**; among candidate nonmatches: '
        f'**{report["B1_cbf_fill_users_among_candidate_nonmatches"]}**.',
        'A promoted historical repeat outside the pool is not a CBF-fill item.', '',
        '## Development overlap and window checks', '',
        '| Cohort | Size | Official overlap | Same cutoff | Same horizon | Both same |',
        '|---|---:|---:|---|---|---|']
    for name, c in report['development_cohorts'].items():
        lines.append(f'| {name} | {c["users"]} | {c["official_overlap"]} | {c["same_cutoff"]} | '
                     f'{c["same_horizon"]} | {c["same_cutoff_and_horizon"]} |')
    clean = report['clean_comparison']
    lines += ['', f'Official users in the development union: **{report["development_union_official_overlap"]}**.',
        '', '## Clean comparison', '',
        f'Excludes the union of all three development cohorts: **{clean["users"]} users**, '
        f'**{clean["buyers"]} buyers**.', '',
        '| Method | All clean users nDCG@10 | Clean buyers nDCG@10 |', '|---|---:|---:|']
    for name, m in clean['methods'].items():
        lines.append(f'| {name} | {m["ndcg_at_10"]:.4f} | {m["ndcg_at_10_nonempty"]:.4f} |')
    lines += ['', 'B1 versus Latest buy paired clean-buyer counts: ' +
        json.dumps(clean['paired_B1_vs_latest_buy']) + '.', '',
        '## Validation', '', 'B1 format validated with starter `validate_ranking`: **True**.',
        'Prediction files: 5,000 data rows each, 500 users, ranks 1–10, distinct eligible IDs.',
        'Evaluator: **not run, evaluator not on this machine**.',
        'Rule-source SHA-256: `' + report['rule_source_sha256'] + '`.',
        'Plan SHA-256: `' + report['plan_sha256'] + '`.',
        'Protected input hashes unchanged: **True**. No models, significance tests, or commits.', '']
    text = '\n'.join(lines)
    pattern = re.compile(r'\b[0-9A-F]{20}\b')
    check(not pattern.search(text) and not pattern.search(json.dumps(report)), 'Privacy scan failed')
    write_json(ROOT / 'results' / 'official_comparison.json', report)
    (ROOT / 'results' / 'official_comparison.md').write_text(text)
    scan = [ROOT / 'PLAN_OFFICIAL_COMPARISON.md', ROOT / 'results' / 'official_comparison.json',
            ROOT / 'results' / 'official_comparison.md'] + list((ROOT / 'scripts').glob('*.py'))
    count = sum(len(pattern.findall(p.read_text())) for p in scan)
    check(count == 0, 'Customer-ID pattern found outside outputs; stop')
    print(text)
    print('ID_scan_files', len(scan), 'ID_scan_matches', count)
    for path in sorted(scan + [p for p in OUT.rglob('*') if p.is_file()]):
        print(path.relative_to(ROOT), 'SHA-256', sha(path))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['gates', 'finish'])
    args = parser.parse_args()
    try:
        gates() if args.phase == 'gates' else finish()
    except Exception as error:
        # Do not leak raw exceptions or per-user values from imported code.
        import traceback
        with (OUT / (args.phase + '_private_failure.log')).open('a') as stream:
            traceback.print_exc(file=stream)
        print('STOP: comparison phase failed; exception type:', type(error).__name__)
        raise SystemExit(1)
