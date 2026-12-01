"""Report reconstruction gates without exposing IDs or running model/rule scoring."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Rustam' / 'team_rankings_private'
RUN = ROOT / 'outputs' / 'official_all_cand'


def load(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    protocol = load(RUN / 'protocol.json')
    supplied = load(SOURCE / 'starter_protocol.json')
    prepared = load(SOURCE / 'prepared.json')
    metrics = load(RUN / 'metrics.json')['methods']
    reference = load(ROOT / 'Rustam' / 'official_summary.json')['metrics']
    users = (SOURCE / 'users.txt').read_text().splitlines()
    frozen_rows = [json.loads(line) for line in
                   (SOURCE / 'candidate_order.jsonl').read_text().splitlines()]
    frozen = {row['user_id']: row['candidate_ids'] for row in frozen_rows}
    contexts = [json.loads(line) for line in
                (RUN / 'contexts.jsonl').read_text().splitlines()]
    matching = sum([asset['id'] for asset in ctx['candidate_assets'][:50]]
                   == frozen[ctx['user_id']] for ctx in contexts)
    baseline_matches = {
        name: {key: round(value[key], 4) == round(reference[name][key], 4)
               for key in ('ndcg_at_10', 'ndcg_at_10_nonempty')}
        for name, value in metrics.items()
    }
    gates = {
        'hash_equals_prepared_protocol_sha256':
            protocol['protocol_hash'] == prepared['protocol_sha256'],
        'hash_equals_supplied_starter_protocol_hash':
            protocol['protocol_hash'] == supplied['protocol_hash'],
        'eligible_assets_785': len(protocol['eligible_assets']) == 785,
        'buyers_71': all(m['nonempty_truth_users'] == 71 for m in metrics.values()),
        'users_same_order': protocol['users'] == users,
        'first50_match_all_500': matching == len(contexts) == len(users) == 500,
        'four_baselines_match_4dp': all(all(v.values()) for v in baseline_matches.values()),
        'A_C_raw_match_4dp': None,
    }
    report = {
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'stopped_required_protocol_gates_failed',
        'comparison_only': True,
        'input_directory': 'Rustam/team_rankings_private',
        'plan_sha256': sha(ROOT / 'PLAN_OFFICIAL_COMPARISON.md'),
        'starter_sha256': sha(ROOT.parent / 'Session 3' / 'starter.py'),
        'evaluator': 'not run, evaluator not on this machine',
        'gates': gates,
        'first50_matching_users': matching,
        'first50_mismatching_users': len(contexts) - matching,
        'hashes': {
            'reconstructed_protocol_hash': protocol['protocol_hash'],
            'reconstructed_protocol_file_sha256': sha(RUN / 'protocol.json'),
            'prepared_protocol_sha256': prepared['protocol_sha256'],
            'supplied_starter_protocol_hash': supplied['protocol_hash'],
            'supplied_starter_protocol_file_sha256': sha(SOURCE / 'starter_protocol.json'),
        },
        'protocol_fields_differing_from_supplied_starter':
            [key for key in sorted(set(protocol) | set(supplied))
             if protocol.get(key) != supplied.get(key)],
        'candidate_count_reconstructed': protocol['candidate_count'],
        'candidate_count_supplied': supplied['candidate_count'],
        'baseline_metrics': metrics,
        'baseline_matches_4dp': baseline_matches,
        'deferred_due_to_stop_gate': [
            'A/C/raw scoring', 'repeat-first rule and timing', 'B1 validation',
            'paired counts', 'repeat coverage', 'development protocol checks',
            'clean comparison'],
        'models_run': False,
        'significance_tests_run': False,
        'rule_run': False,
    }
    lines = [
        '# Official comparison — stopped at protocol gates', '',
        'Comparison only, not the team submission.', '',
        'Amendment 1 was appended and hashed before scoring. Inputs were found relocated',
        'under `Rustam/`; a timestamped path-resolution note was appended before the retry.',
        'The initial attempt failed before scoring; both logs are retained under outputs.', '',
        '## Required checks', '',
        '| Check | Result |', '|---|---|',
    ]
    lines += [f'| {name} | {value if value is not None else "Not run after gate failure"} |'
              for name, value in gates.items()]
    lines += ['', f'Frozen top-50 matches: **{matching}/500**; mismatches: **{500-matching}**.', '',
              '## Reconstructed baseline scores', '',
              '| Method | Users | Buyers | nDCG@10 all | nDCG@10 buyers |',
              '|---|---:|---:|---:|---:|']
    for name, m in metrics.items():
        lines.append(f'| {name} | {m["users"]} | {m["nonempty_truth_users"]} | '
                     f'{m["ndcg_at_10"]:.4f} | {m["ndcg_at_10_nonempty"]:.4f} |')
    lines += ['', '## Hash diagnostics', '']
    lines += [f'- {key}: `{value}`' for key, value in report['hashes'].items()]
    lines += ['', 'The reconstructed and supplied starter protocols differ only in',
              '`candidate_count` (785 versus 50) and `protocol_hash`.',
              'The instructor protocol file SHA-256 recorded in prepared metadata is a',
              'different reference from the starter internal protocol hash. Neither exact',
              'comparison requested by the gate passes. No hashes or rankings were rebound.', '',
              '## Stop decision', '',
              'The required hash and candidate-order checks failed. Per instruction, no',
              'A/C/raw scoring, rule application, B1 validation, paired counts, repeat',
              'coverage, or clean comparison was performed after these failures.', '',
              'Instructor evaluator: **not run, evaluator not on this machine**.',
              'No model runs, significance tests, protected-input edits, or commits.', '']
    serialized = json.dumps(report, indent=2) + '\n'
    markdown = '\n'.join(lines)
    pattern = re.compile(r'\b[0-9A-F]{20}\b')
    assert not pattern.search(serialized) and not pattern.search(markdown)
    (ROOT / 'results' / 'official_comparison.json').write_text(serialized)
    (ROOT / 'results' / 'official_comparison.md').write_text(markdown)
    outside = [ROOT / 'PLAN_OFFICIAL_COMPARISON.md', Path(__file__),
               ROOT / 'results' / 'official_comparison.json',
               ROOT / 'results' / 'official_comparison.md']
    matches = sum(len(pattern.findall(path.read_text())) for path in outside)
    print('ID_scan_files', len(outside), 'ID_scan_matches', matches)
    assert matches == 0
    print(json.dumps(report, indent=2))
    for path in sorted(outside + [p for p in (ROOT / 'outputs').rglob('*') if p.is_file()]):
        print(path.relative_to(ROOT), 'SHA-256', sha(path))


if __name__ == '__main__':
    main()
