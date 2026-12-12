"""433-user orchestration; private inputs/logs stay local, output is aggregates only.

official_433 is the requested path/method-list-only copy of the previous driver.
Only its generic helpers are used: its legacy gates/finish/main are never invoked.
The frozen repeat_first function is imported unchanged and called with V2 only.
"""
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone

sys.dont_write_bytecode = True
import official_433 as common

ROOT, OUT, SOURCE = common.ROOT, common.OUT, common.SOURCE
SESSION, DATA = common.SESSION, common.DATA
PACKAGE = ROOT.parent.parent / 'FAR_Trans_GSB_FKN_Final_433_v2'
load, rows, sha, check = common.load, common.rows, common.sha, common.check
starter = common.starter
COMMANDS = []
RESUME = sys.argv[1:] == ['--resume']
ENV = dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1')
EXPECTED = {'A': 0.1896, 'C': 0.1900, 'cbf': 0.1919, 'latest_buy': 0.5017,
            'latest_buy_or_sell': 0.4875, 'popularity': 0.2164}
LABELS = {'cbf': 'CBF', 'latest_buy': 'Latest buy',
          'latest_buy_or_sell': 'Latest buy or sell', 'popularity': 'Popularity'}
ARM_NAMES = {'A': 'structured_history', 'C': 'fact_preserving_summary'}
PAIRS = [('A+R', 'A'), ('C+R', 'C'), ('B1', 'A'), ('C+R-all', 'C'),
         ('B1', 'CBF+R-all'), ('B1', 'latest_buy')]


def command(args, cwd, log):
    COMMANDS.append({'cwd': str(cwd), 'command': shlex.join(args),
                     'environment': {'PYTHONHASHSEED': '0', 'PYTHONDONTWRITEBYTECODE': '1'},
                     'private_log': str(log.relative_to(ROOT))})
    common.write_json(OUT / 'commands.json', COMMANDS)
    with log.open('x') as stream:
        result = subprocess.run(args, cwd=cwd, env=ENV, stdout=stream, stderr=subprocess.STDOUT)
    check(result.returncode == 0, 'Subprocess failed; private log retained')


def rebuild(count, destination):
    if RESUME and destination.exists():
        p = load(destination / 'protocol.json')
        check(p['candidate_count'] == count and p['cutoff'] == '2021-09-01', 'Resume rebuild protocol')
        check(not load(destination / 'metrics.json')['custom_failures'], 'Resume rebuild failures')
        return
    check(not destination.exists(), 'Rebuild destination exists; refusing overwrite')
    command(['python3', str(SESSION / 'starter.py'), 'run', '--data-dir', str(DATA),
             '--users-file', str(SOURCE / 'users.txt'), '--cutoff', '2021-09-01',
             '--horizon-days', '60', '--candidate-count', str(count),
             '--output-dir', str(destination)], ROOT.parent, OUT / (destination.name + '.log'))


def strict_score(name, response):
    # score_cli adapts only protocol_hash, verifies all other fields unchanged,
    # and invokes starter with --on-invalid error. Capture exact command provenance.
    destination = OUT / 'official_scores' / name
    if RESUME and destination.exists():
        protocol = load(common.RUN / 'protocol.json')
        check(load(destination / 'protocol.json') == protocol, 'Resume score protocol')
        saved = rows(OUT / 'official_responses' / (name + '.jsonl'))
        check(saved == [dict(r, protocol_hash=protocol['protocol_hash']) for r in response], 'Resume response content')
        metrics = load(destination / 'metrics.json')
        check(not metrics['custom_failures'], 'Resume scoring failures')
        return metrics['methods']['custom']
    COMMANDS.append({'cwd': str(ROOT), 'command': shlex.join([
        sys.executable, str(SESSION / 'starter.py'), 'run', '--data-dir', str(DATA),
        '--users-file', str(SOURCE / 'users.txt'), '--cutoff', '2021-09-01',
        '--horizon-days', '60', '--candidate-count', '785', '--output-dir', str(destination),
        '--stage', 'ranker', '--responses', str(OUT / 'official_responses' / (name + '.jsonl')),
        '--on-invalid', 'error']), 'environment': {'PYTHONHASHSEED': '0', 'PYTHONDONTWRITEBYTECODE': '1'},
        'private_log': 'outputs/' + name + '_strict_scoring.log'})
    common.write_json(OUT / 'commands.json', COMMANDS)
    return common.score_cli(name, response)


def main():
    check(os.environ.get('PYTHONHASHSEED') == '0', 'Require PYTHONHASHSEED=0')
    check(sys.argv[1:] in ([], ['--resume']), 'Only --resume is supported')
    if RESUME:
        check(OUT.exists() and not (ROOT / 'results/official_433.json').exists(), 'Resume requires interrupted outputs')
        COMMANDS.extend(load(OUT / 'commands.json'))
    else:
        check(not OUT.exists(), 'Output directory exists; refusing overwrite')
        OUT.mkdir()
    inputs = [p for p in SOURCE.iterdir() if p.is_file()]
    inputs += [SESSION / 'starter.py', SESSION / 'scripts/hw3_repeat_first.py',
               SESSION / 'scripts/hw3_paired_analysis.py', ROOT / 'PLAN_433.md',
               PACKAGE / 'fkn_final_evaluate.py', PACKAGE / 'protocol.json', PACKAGE / 'users.txt',
               PACKAGE / 'far_trans_starter/starter.py',
               ROOT.parent / 'Final paper work/rankings_433_private.zip',
               ROOT.parent / 'Final paper work/FAR_Trans_GSB_FKN_Final_433_v2.zip']
    instructor = load(PACKAGE / 'protocol.json')
    inputs += [DATA / name for name in instructor['source_sha256']]
    before = {str(p): sha(p) for p in inputs}
    check(sha(SESSION / 'starter.py') == 'c19b21adeb824737d09835fb5b8818e2d310fee83e5af909eaf8897ea1705b24', 'Starter hash')
    rule_path = SESSION / 'scripts/hw3_repeat_first.py'
    check(sha(rule_path) == 'e1401a71475dcd50c0db56f01284f0086e76a6d12f1e0d9846c1a088a067c437', 'Rule hash')
    for name, prefix in [('fkn_final_evaluate.py', 'f1d0db35'), ('protocol.json', '6bd2b7ef'), ('users.txt', 'eaf915bb')]:
        check(sha(PACKAGE / name).startswith(prefix), 'Instructor hash gate')
    check((PACKAGE / 'users.txt').read_bytes() == (SOURCE / 'users.txt').read_bytes(), 'User file gate')
    check(all(sha(DATA / name) == digest for name, digest in instructor['source_sha256'].items()), 'Data hash gate')
    supplied = load(SOURCE / 'starter_protocol.json')
    users = (SOURCE / 'users.txt').read_text().splitlines()
    check(len(users) == len(set(users)) == 433, 'User count gate')
    check(len(supplied['eligible_assets']) == instructor['eligible_assets'] == 785, 'Eligible universe gate')
    rebuild(50, OUT / 'official_50')
    p50 = load(OUT / 'official_50/protocol.json')
    check(p50 == supplied, 'STOP: 50-candidate protocol mismatch')
    rebuild(len(supplied['eligible_assets']), common.RUN)
    protocol = load(common.RUN / 'protocol.json')
    check(protocol['users'] == p50['users'] == users, 'Rebuild user order gate')
    frozen_rows = rows(SOURCE / 'candidate_order.jsonl')
    frozen = {r['user_id']: r['candidate_ids'] for r in frozen_rows}
    check(len(frozen_rows) == len(frozen) == len(users) and set(frozen) == set(users), 'Frozen user coverage')
    check(all(len(v) == len(set(v)) == 50 for v in frozen.values()), 'Frozen candidate count')
    diagnostics = {}
    for label, directory in [('candidate_count_50', OUT / 'official_50'), ('all_eligible_first50', common.RUN)]:
        contexts = rows(directory / 'contexts.jsonl')
        diagnostics[label] = {'matching_users': sum(
            [a['id'] for a in c['candidate_assets'][:50]] == frozen[c['user_id']] for c in contexts),
            'users': len(contexts)}
    metrics = load(common.RUN / 'metrics.json')['methods']
    check(metrics == load(OUT / 'official_50/metrics.json')['methods'], 'Baselines differ between rebuilds')
    rankings = {}
    with (common.RUN / 'predictions.csv').open() as stream:
        for r in csv.DictReader(stream):
            rankings.setdefault(r['method'], {}).setdefault(r['user_id'], []).append(r['ISIN'])
    for arm, name in ARM_NAMES.items():
        response = rows(SOURCE / (name + '_rankings.jsonl'))
        check([r['user_id'] for r in response] == users, 'Arm user order')
        check(all(r['protocol_hash'] == supplied['protocol_hash'] for r in response), 'Arm source protocol')
        rankings[arm] = {r['user_id']: starter.validate_ranking(r['ranked_ids'], frozen[r['user_id']]) for r in response}
        metrics[arm] = strict_score(arm, response)
    gates = {name: round(metrics[name]['ndcg_at_10'], 4) == expected for name, expected in EXPECTED.items()}
    gate_report = {'score_gates_4dp': gates, 'scores': {n: metrics[n]['ndcg_at_10'] for n in EXPECTED},
                   'candidate_diagnostics': diagnostics, 'protocol_equal': True}
    common.write_json(OUT / 'gate_checks.json', gate_report)
    print(json.dumps(gate_report, indent=2), flush=True)
    check(all(gates.values()), 'STOP: score gate failed: ' + ', '.join(n for n, ok in gates.items() if not ok))

    contexts = {c['user_id']: c for c in rows(common.RUN / 'contexts.jsonl')}
    assets, _, history, future, end, _ = starter.load_data(DATA, protocol['cutoff'], 60)
    check(sorted(assets) == protocol['eligible_assets'] and end == protocol['end_exclusive'], 'Data protocol')
    events = starter.scan_recent_events(DATA, protocol['cutoff'], assets)
    latest, restricted, full = {}, {}, {}
    for u in users:
        context = contexts[u]
        check({a['id']: a['buy_count'] for a in context['history']} == dict(history.get(u, {})), 'History check')
        last = {}
        for timestamp, isin, kind in events.get(u, []):
            check(timestamp < protocol['cutoff'], 'Future event in rule input')
            if kind == 'Buy':
                last[isin] = max(last.get(isin, timestamp), timestamp)
        latest[u] = last
        by_id = {a['id']: a for a in context['candidate_assets']}
        authoritative = frozen[u]
        remainder = [a['id'] for a in context['candidate_assets'] if a['id'] not in set(authoritative)]
        restricted[u] = dict(context, candidate_assets=[by_id[i] for i in authoritative])
        full[u] = dict(context, candidate_assets=[by_id[i] for i in authoritative + remainder])
    spec = importlib.util.spec_from_file_location('frozen_repeat_rule', rule_path)
    rule = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rule)
    timings = {}
    for name, arm, scope in [('A+R', 'A', restricted), ('C+R', 'C', restricted),
                              ('B1', 'A', full), ('C+R-all', 'C', full),
                              ('CBF+R-all', 'cbf', contexts)]:
        start = time.perf_counter()
        rankings[name] = {u: rule.repeat_first(scope[u], rankings[arm][u], latest[u], 'V2') for u in users}
        timings[name] = time.perf_counter() - start
        response = [{'user_id': u, 'stage': 'ranker', 'protocol_hash': protocol['protocol_hash'],
                     'ranked_ids': rankings[name][u]} for u in users]
        metrics[name] = strict_score(name, response)
    # Evaluation labels are consumed in memory only for fixed scoring and aggregate coverage.
    truth = {u: future.get(u, set()) & set(contexts[u]['eligible_asset_ids']) for u in users}
    scores = {name: {u: starter.ndcg10(ranking[u], truth[u]) for u in users} for name, ranking in rankings.items()}
    for name in rankings:
        check(common.aggregate(scores[name], users, truth)['ndcg_at_10'] == metrics[name]['ndcg_at_10'], 'Starter full-precision check')
    pairs = {LABELS.get(left, left) + ' vs ' + LABELS.get(right, right):
             dict(zip(('better', 'same', 'worse'), common.paired(scores[left], scores[right], users).values()))
             for left, right in PAIRS}
    repeats = {u: truth[u] & set(history.get(u, {})) for u in users}
    coverage = {'users_with_repeat_purchase': sum(bool(v) for v in repeats.values()),
                'repeat_user_asset_pairs': sum(map(len, repeats.values())),
                'repeat_user_asset_pairs_inside_frozen50': sum(len(v & set(frozen[u])) for u, v in repeats.items()),
                'users_with_repeat_purchase_inside_frozen50': sum(bool(v & set(frozen[u])) for u, v in repeats.items())}
    results = {}
    for name in ['A', 'C', 'cbf', 'latest_buy', 'latest_buy_or_sell', 'popularity',
                 'A+R', 'C+R', 'B1', 'C+R-all', 'CBF+R-all']:
        prediction = OUT / (name + '.csv')
        stream = io.StringIO(newline='')
        writer = csv.writer(stream)
        writer.writerow(['method', 'user_id', 'rank', 'ISIN'])
        for u in users:
            starter.validate_ranking(rankings[name][u], contexts[u]['eligible_asset_ids'])
            writer.writerows((name, u, rank, isin) for rank, isin in enumerate(rankings[name][u], 1))
        content = stream.getvalue()
        if RESUME and prediction.exists():
            check(prediction.read_bytes() == content.encode(), 'Resume predictions differ')
        else:
            with prediction.open('x', newline='') as destination:
                destination.write(content)
        with prediction.open() as stream:
            check(sum(1 for _ in csv.DictReader(stream)) == 4330, 'Prediction row count')
        evaluator_log = OUT / (name + '_evaluator.log')
        complete = False
        if RESUME and evaluator_log.exists():
            try:
                existing = load(evaluator_log)
                complete = (existing['predictions_sha256'] == sha(prediction) and
                            existing['protocol_sha256'] == sha(PACKAGE / 'protocol.json') and
                            existing['method'] == name)
            except (ValueError, KeyError):
                complete = False
            if not complete:
                archived = evaluator_log.with_suffix('.interrupted.log')
                check(not archived.exists(), 'Interrupted log archive exists')
                evaluator_log.rename(archived)
        if not complete:
            command(['python3', 'fkn_final_evaluate.py', '--data-dir', str(DATA),
                     '--predictions', str(prediction)], PACKAGE, evaluator_log)
        evaluated = load(evaluator_log)
        official = evaluated['metrics']['ndcg_at_10']
        results[name] = {'label': LABELS.get(name, name), 'starter_ndcg_at_10': metrics[name]['ndcg_at_10'],
                         'evaluator_ndcg_at_10': official,
                         'evaluator_equals_starter_full_precision': official == metrics[name]['ndcg_at_10'],
                         'rule_seconds': timings.get(name), 'prediction_rows': 4330,
                         'prediction_sha256': sha(prediction),
                         'scope': ('ranks outside the 50 candidates' if name in ('B1', 'C+R-all') else
                                   'all eligible assets, plain CBF order' if name == 'CBF+R-all' else
                                   'within the 50 candidates' if name in ('A', 'C', 'A+R', 'C+R') else 'all eligible assets')}
    check(all(sha(Path(p)) == digest for p, digest in before.items()), 'Protected input changed')
    report = {'status': 'completed_fixed_comparison', 'comparison_only': True,
              'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'users': 433,
              'nonempty_truth_users': sum(bool(truth[u]) for u in users), 'eligible_assets': len(assets),
              'cutoff': protocol['cutoff'], 'horizon_days': 60, 'rule': 'unchanged V2',
              'method_aliases': {'B1': 'A+R-all'}, 'methods': results, 'paired_all_users': pairs,
              'paired_equality': 'Exact score equality, all 433 users; no significance tests',
              'repeat_coverage': coverage, 'rule_runtime_seconds_total': sum(timings.values()),
              'timing_scope': 'Rule calls only over 433 users per method; excludes preparation and scoring',
              'checks': gate_report, 'protected_inputs_unchanged': True,
              'input_sha256': before, 'script_sha256': {p.name: sha(p) for p in (ROOT / 'scripts').glob('*.py')},
              'evaluator_status': 'Ran package evaluator from package folder on all 11 method prediction CSVs',
              'all_evaluator_scores_equal_starter_full_precision': all(v['evaluator_equals_starter_full_precision'] for v in results.values()),
              'models_run': False, 'tuning': False, 'significance_tests': False,
              'commands_in_order': COMMANDS,
              'execution_recovery': 'Initial shell timed out after 120 seconds during evaluator calls. Resumed with --resume; completed rebuilds and strict scores validated and reused, existing CSV bytes checked. Incomplete evaluator call retried; rule-call timings measured on recovery.' if RESUME else None,
              'ai_tools': {'OpenCode': '1.19.6', 'session_model': 'openai/gpt-6-astra',
                           'planning_prompts_checking': 'Claude Opus 5.5 in claude.ai (user-specified credit)'}}
    save(report)


def save(report):
    lines = ['# Official 433-user repeat-first comparison', '',
             '**Comparison only, not the team submission. Frozen V2; no tuning.**', '',
             'All scores and paired counts use all 433 users. B1 = A+R-all.', '',
             '| Method | Starter nDCG@10 | Evaluator nDCG@10 | Exact equality | Rule seconds |',
             '|---|---:|---:|---|---:|']
    for name, m in report['methods'].items():
        timing = '—' if m['rule_seconds'] is None else f'{m["rule_seconds"]:.9f}'
        lines.append(f'| {m["label"]} | {m["starter_ndcg_at_10"]!r} | {m["evaluator_ndcg_at_10"]!r} | {m["evaluator_equals_starter_full_precision"]} | {timing} |')
    lines += ['', 'B1 and C+R-all: **ranks outside the 50 candidates**. A+R and C+R are restricted',
              'to the frozen 50. CBF+R-all uses plain reconstructed CBF order over all eligible assets.',
              'It measures what the LLM order adds inside the hybrid.', '',
              '## Paired counts', '', '| Comparison | Better | Same | Worse |', '|---|---:|---:|---:|']
    for pair, counts in report['paired_all_users'].items():
        lines.append(f'| {pair} | {counts["better"]} | {counts["same"]} | {counts["worse"]} |')
    lines += ['', report['paired_equality'] + '.', '', '## Repeat coverage', '']
    lines += [f'- {name}: **{value}**' for name, value in report['repeat_coverage'].items()]
    lines += ['', '## Checks and evaluator', '', f'- Nonempty evaluation users: {report["nonempty_truth_users"]}.',
              '- Exact 50-candidate starter protocol equality: passed.',
              '- All six score reproduction gates at four decimals: passed.',
              '- Dataset and package checksum gates: passed; package and Rustam user files are byte-identical.',
              '- Strict starter CLI scoring: all seven A/C and hybrid rankings passed, no repairs or fallback.',
              '- Each published method has a private CSV with 4,330 data rows; evaluator validates user/asset/rank coverage.',
              '- Protected input hashes unchanged: true.',
              '- ' + report['evaluator_status'] + '.',
              '- All evaluator scores equal starter at full precision: ' + str(report['all_evaluator_scores_equal_starter_full_precision']) + '.',
              '- Candidate matching: ' + json.dumps(report['checks']['candidate_diagnostics']) + '.',
              '- Rustam frozen candidates are authoritative for A/C hybrids.',
              '- Rule runtime total: ' + repr(report['rule_runtime_seconds_total']) + ' seconds.',
              '- ' + report['timing_scope'] + '.', '', '## Inputs and SHA-256', '']
    lines += [f'- `{path}`: `{digest}`' for path, digest in report['input_sha256'].items()]
    lines += ['', '## AI tools', '', '- OpenCode 1.19.6; model `openai/gpt-6-astra`.',
              '- Claude Opus 5.5 in claude.ai for planning, prompts, and checking (user-specified credit).', '']
    text = '\n'.join(lines)
    readme = ['# Task E: final 433-user comparison', '',
              'Comparison only, not the team submission. Applies the unchanged frozen repeat-first rule',
              'to Rustam structured-history (A) and fact-preserving-summary (C) rankings.',
              'Private archives, package, datasets, extracted rankings, predictions, and logs are not in the repo.',
              'The prescore plan is `PLAN_433.md`; full aggregate provenance is in `results/official_433.json`.', '',
              '## Execution', '',
              'The local working copy is nested at `Final/Final433`; the team clone publishes it at `Project/Final433`.',
              'Paths below reproduce the actual local run. Private inputs must be supplied separately.',
              '`official_433.py` is the requested copy of the previous driver with paths and method lists changed only.',
              'Its historical gates/finish CLI is retained as source, not used for this task. Run `run_433.py` instead;',
              'it uses generic helpers from that copy and imports the unchanged `repeat_first` function with V2.',
              'No prior 500-user data or development cohort is loaded.', '',
              'Preparation: archive extraction refused existing destinations, validated safe member paths, and',
              'flattened the instructor archive’s single top-level directory into',
              '`../FAR_Trans_GSB_FKN_Final_433_v2/`. Package hashes and user-file byte equality passed before scoring.',
              'The plan was saved before either starter rebuild. All raw subprocess output is retained privately.', '',
              'Orchestration command (from the local `Final` directory):', '', '```bash',
              'PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 python3 Final433/scripts/run_433.py',
              '# Resume after the shell timeout (completed outputs are verified, not overwritten):',
              'PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 python3 Final433/scripts/run_433.py --resume', '```', '',
              report['execution_recovery'] or 'Completed without interruption.', '',
              '### Exact scoring commands, in execution order', '',
              'Every command below ran with `PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1`.']
    for i, c in enumerate(COMMANDS, 1):
        readme += ['', f'{i}. Working directory: `{c["cwd"]}`', '', '```bash', c['command'], '```']
    readme += ['', 'Reproduction reruns refuse existing output directories. Starter rebuild/strict-scoring',
               'subdirectories also contain private multi-method intermediate CSVs; the eleven top-level',
               'method CSVs are the evaluator inputs, each with exactly one method and 4,330 rows.', '', text]
    payloads = {ROOT / 'results/official_433.json': json.dumps(report, indent=2, allow_nan=False) + '\n',
                ROOT / 'results/official_433.md': text,
                ROOT / 'README.md': '\n'.join(readme)}
    pattern = re.compile(r'\b[0-9A-F]{20}\b')
    check(all(not pattern.search(v) for v in payloads.values()), 'Public report ID scan')
    for p, content in payloads.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('x') as stream:
            stream.write(content)
    public = list(payloads) + [ROOT / 'PLAN_433.md'] + list((ROOT / 'scripts').glob('*.py'))
    check(all(not pattern.search(p.read_text()) for p in public), 'Public file ID scan')
    print(text, flush=True)
    print('Public ID scan: zero matches across', len(public), 'files', flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Never print raw imported exceptions: some include private customer IDs.
        import traceback
        OUT.mkdir(exist_ok=True)
        with (OUT / 'private_failure.log').open('a') as stream:
            traceback.print_exc(file=stream)
        print('STOP: orchestration failed; private log retained; type:', type(error).__name__, flush=True)
        raise SystemExit(1)
