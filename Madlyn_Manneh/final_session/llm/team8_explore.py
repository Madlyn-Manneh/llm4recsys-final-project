"""Team 8 LLM variants: rerank of the hybrid top 20, Encoder rewrites, knowledge rewrites.

Applies LLM_SELECTION_RULE.md: the eligible LLM variant with the highest development mean
becomes the submission (method team8_llm); team8_final is the non-LLM baseline.
Never prints a customer ID.
Commands:
  check --package-dir P --data-dir D --fill-dir F --rerank-dir H --knowledge-dir K --course-dir C
      No score. Gates: candidate lists equal our top 20, first ten equal team8_final,
      every LLM ranking is 10 distinct assets from the user's 20, original texts equal
      the starter's source_text. Prints counts and True/False only.
  run   (same arguments) --rule-file R --csv-dir O --submission-dir U --summary S
      Development scores (3 cutoffs), selection by the rule, official CSVs scored by
      fkn_final_evaluate.py, paired counts against each matched control and the baseline.
      O and U hold customer IDs: keep them outside the repo. U gets predictions.csv
      (method team8_llm) and run.json. S has aggregates only.
H: one folder per cutoff with candidate_order.jsonl, raw_history_rankings.jsonl,
   structured_history_rankings.jsonl. K and C: one folder per cutoff with
   original_text.json and generated_text.json (K = knowledge rewrites,
   C = the earlier course paraphrase rewrites).
"""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SUBMITTED_SHA = 'e8beba1bde9511b11ff4368f9d75cd7d1ee995e9c419b0ac7882ca6dff9578d6'
STAGES = ('raw_history', 'structured_history')
TEXTS = ('course', 'knowledge')
# LLM_SELECTION_RULE.md: eligible LLM variants in tie-break order; knowledge rewrites excluded.
ELIGIBLE = ('rerank_raw_history', 'rerank_structured_history', 'fill_course', 'encoder_course')
BASELINE = 'rerank_control'  # first ten of the top 20 = team8_final


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def jsonl(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


class Setup:
    def __init__(self, args):
        self.args = args
        self.package = Path(args.package_dir).resolve()
        sys.path.insert(0, str(Path(args.fill_dir).resolve()))
        import team8_fill as t
        self.t = t
        self.starter, self.encoder = t.load_modules(self.package)
        self.official_users = (self.package / 'users.txt').read_text().split()

    def window(self, cutoff):
        w = self.t.Window(self.starter, self.encoder, self.args.data_dir, cutoff)
        users = self.official_users if cutoff == self.t.OFFICIAL_CUTOFF else w.cohort()
        return w, users

    def top20(self, w, uid):
        t = self.t
        saved, t.K = t.K, 20
        try:
            return w.rank(uid, 'weighted', 'itemcf', 10)
        finally:
            t.K = saved

    def rerank(self, cutoff):
        folder = Path(self.args.rerank_dir) / cutoff
        cands = {r['user_id']: r['candidate_ids'] for r in jsonl(folder / 'candidate_order.jsonl')}
        ranks = {s: {r['user_id']: r for r in jsonl(folder / f'{s}_rankings.jsonl')} for s in STAGES}
        return cands, ranks

    def texts(self, w, cutoff):
        """Return {name: vectors} for original, course and knowledge; None if a gate fails."""
        ours = {i: self.encoder.source_text(w.assets[i]) for i in w.eligible}
        original = self.encoder.tfidf(ours)
        out, status = {'original': original}, {}
        for name, root in (('course', self.args.course_dir), ('knowledge', self.args.knowledge_dir)):
            folder = Path(root) / cutoff
            o = json.loads((folder / 'original_text.json').read_text(encoding='utf-8'))
            g = json.loads((folder / 'generated_text.json').read_text(encoding='utf-8'))
            ok = o == ours and set(g) == set(ours)
            status[name] = ok
            if ok:
                out[name] = self.encoder.combine_views(original, self.encoder.tfidf(g))
        return out, status


def encoder_alone(s, w, uid, vectors, pop):
    """The course Encoder's predict(): full eligible universe, popularity for cold profiles."""
    scores = s.encoder.history_scores(w.history.get(uid, {}), vectors)
    if not any(scores.values()):
        scores = pop
    return sorted(w.eligible, key=lambda i: (-scores.get(i, 0.0), i))[:10]


def encoder_fill(s, w, uid, vectors):
    chosen = w.prefix(uid, 'weighted')[:10]
    seen = set(chosen)
    scores = s.encoder.history_scores(w.history.get(uid, {}), vectors)
    rest = sorted((i for i in w.eligible if i not in seen), key=lambda i: (-scores.get(i, 0.0), w.recent_rank[i]))
    return chosen + rest[:10 - len(chosen)]


def variants(s, w, users, cutoff):
    """Return {variant: {uid: top10}} and rerank flag counts."""
    cands, ranks = s.rerank(cutoff)
    vec, _ = s.texts(w, cutoff)
    pop = s.starter.popularity_scores(w.history, w.assets)
    v = {'rerank_control': {u: cands[u][:10] for u in users}}
    flags = {}
    for st in STAGES:
        v[f'rerank_{st}'] = {u: ranks[st][u]['ranked_ids'] for u in users}
        flags[st] = {k: sum(bool(ranks[st][u].get(k)) for u in users)
                     for k in ('fallback', 'parse_repaired', 'context_limit_error')}
        flags[st]['identical_to_control_top10'] = sum(ranks[st][u]['ranked_ids'] == cands[u][:10] for u in users)
    for name in ('original',) + TEXTS:
        v[f'encoder_{name}'] = {u: encoder_alone(s, w, u, vec[name], pop) for u in users}
    v['fill_tfidf'] = {u: w.rank(u, 'weighted', 'tfidf', 10) for u in users}
    for name in TEXTS:
        v[f'fill_{name}'] = {u: encoder_fill(s, w, u, vec[name]) for u in users}
    # Headroom of the rerank: a target ranked 11-20, and the best order of the 20.
    allowed = set(w.eligible)
    head = {'users_with_target_in_11_20': 0, 'oracle_top20': 0.0}
    for u in users:
        rel = w.truth.get(u, set()) & allowed
        c = cands[u]
        head['users_with_target_in_11_20'] += bool(set(c[10:]) & rel)
        best = [i for i in c if i in rel] + [i for i in c if i not in rel]
        head['oracle_top20'] += s.starter.ndcg10(best[:10], rel)
    head['oracle_top20'] /= len(users)
    return v, flags, head


CONTROLS = {'rerank_raw_history': 'rerank_control', 'rerank_structured_history': 'rerank_control',
            'encoder_course': 'encoder_original', 'encoder_knowledge': 'encoder_original',
            'fill_course': 'fill_tfidf', 'fill_knowledge': 'fill_tfidf'}


def cmd_check(s):
    ok = True
    for cutoff in s.t.DEV_CUTOFFS + (s.t.OFFICIAL_CUTOFF,):
        w, users = s.window(cutoff)
        cands, ranks = s.rerank(cutoff)
        allowed = set(w.eligible)
        same_users = set(cands) == set(users) and all(set(ranks[st]) == set(users) for st in STAGES)
        same_top20, tie_swaps = same_users, 0
        for u in (users if same_users else []):
            ours, theirs = s.top20(w, u), cands[u]
            if ours == theirs:
                continue
            # Item-CF sums run over a set, so the hash seed can flip float-tied scores.
            sc = w.fill_scores(u, 'itemcf')
            tied = (set(ours) == set(theirs) and ours[:10] == theirs[:10]
                    and all(abs(sc.get(x, 0.0) - sc.get(y, 0.0)) <= 1e-12 for x, y in zip(ours[10:], theirs[10:])))
            tie_swaps += tied
            same_top20 &= tied
        prefix_is_final = same_users and all(cands[u][:10] == w.rank(u, 'weighted', 'itemcf', 10) for u in users)
        valid = same_users and all(
            len(r) == 10 and len(set(r)) == 10 and set(r) <= set(cands[u]) and set(r) <= allowed
            for st in STAGES for u in users for r in [ranks[st][u]['ranked_ids']])
        _, text_ok = s.texts(w, cutoff)
        line = (f'{cutoff}: {len(users)} users; candidate users match {same_users}; '
                f'top20 equals team8_fill {same_top20} (float-tie swaps in 11-20: {tie_swaps} users); first ten equal team8_final {prefix_is_final}; '
                f'LLM rankings valid {valid}; original texts match (course {text_ok["course"]}, '
                f'knowledge {text_ok["knowledge"]})')
        print(line)
        ok &= same_users and same_top20 and prefix_is_final and valid and all(text_ok.values())
    print('CHECK PASS' if ok else 'CHECK FAIL')
    return 0 if ok else 1


def paired(a, b, users):
    d = [a[u] - b[u] for u in users]
    return {'mean_delta': sum(d) / len(d), 'better': sum(x > 0 for x in d),
            'same': sum(x == 0 for x in d), 'worse': sum(x < 0 for x in d)}


def cmd_run(s):
    if cmd_check(s) != 0:
        raise SystemExit('gates failed; no scores computed')
    a = s.args
    summary = {'rule_file_sha256': sha(a.rule_file), 'script_sha256': sha(__file__),
               'fill_script_sha256': sha(Path(a.fill_dir) / 'team8_fill.py'),
               'development': {}, 'development_mean': {}, 'official': {}}
    dev = {}
    print('DEVELOPMENT (mean nDCG@10)')
    for cutoff in s.t.DEV_CUTOFFS:
        w, users = s.window(cutoff)
        allowed = set(w.eligible)
        v, flags, head = variants(s, w, users, cutoff)
        per = {n: {u: s.starter.ndcg10(r[u], w.truth[u] & allowed) for u in users} for n, r in v.items()}
        dev[cutoff] = {n: sum(p.values()) / len(users) for n, p in per.items()}
        summary['development'][cutoff] = {
            'users': len(users), 'ndcg_at_10': dev[cutoff], 'rerank_flags': flags, 'rerank_headroom': head,
            'paired_vs_control': {n: paired(per[n], per[c], users) for n, c in CONTROLS.items()}}
    names = list(dev[s.t.DEV_CUTOFFS[0]])
    print(f"{'variant':<28}" + ''.join(f'{c:>12}' for c in s.t.DEV_CUTOFFS) + f"{'mean':>12}  improvement?")
    for n in names:
        m = sum(dev[c][n] for c in s.t.DEV_CUTOFFS) / 3
        summary['development_mean'][n] = m
        verdict = ''
        if n in CONTROLS:
            c = CONTROLS[n]
            wins = sum(dev[k][n] > dev[k][c] for k in s.t.DEV_CUTOFFS)
            mc = sum(dev[k][c] for k in s.t.DEV_CUTOFFS) / 3
            verdict = f'vs {c}: {"YES" if m > mc and wins >= 2 else "no"} ({wins}/3 windows)'
            summary['development'].setdefault('verdicts', {})[n] = {'control': c, 'windows_won': wins,
                                                                    'mean_higher': m > mc,
                                                                    'improvement': m > mc and wins >= 2}
        print(f'{n:<28}' + ''.join(f'{dev[c][n]:>12.6f}' for c in s.t.DEV_CUTOFFS) + f'{m:>12.6f}  {verdict}')
    best = max(ELIGIBLE, key=lambda n: (summary['development_mean'][n], -ELIGIBLE.index(n)))
    summary['selection'] = {'eligible': list(ELIGIBLE), 'selected': best,
                            'development_means': {n: summary['development_mean'][n] for n in ELIGIBLE},
                            'baseline': 'team8_final', 'baseline_development_mean': summary['development_mean'][BASELINE]}
    print(f'SELECTED LLM VARIANT: {best} (development mean {summary["development_mean"][best]:.6f}; '
          f'baseline team8_final {summary["development_mean"][BASELINE]:.6f})')
    for c in s.t.DEV_CUTOFFS:
        d = summary['development'][c]
        print(f"{c}: {d['users']} users; target in 11-20 for {d['rerank_headroom']['users_with_target_in_11_20']}; "
              f"top-20 oracle {d['rerank_headroom']['oracle_top20']:.4f}; flags {d['rerank_flags']}")

    print('OFFICIAL 433 (instructor evaluator; reporting only)')
    w, users = s.window(s.t.OFFICIAL_CUTOFF)
    allowed = set(w.eligible)
    v, flags, head = variants(s, w, users, s.t.OFFICIAL_CUTOFF)
    out = Path(a.csv_dir)
    out.mkdir(parents=True, exist_ok=False)
    off = summary['official']
    off['rerank_flags'], off['rerank_headroom'], off['scores'] = flags, head, {}
    per = {}
    for n, r in v.items():
        method = 'team8_final' if n == 'rerank_control' else n
        path = out / f'{n}.csv'
        with path.open('w', newline='', encoding='utf-8') as f:
            wr = csv.writer(f)
            wr.writerow(['method', 'user_id', 'rank', 'ISIN'])
            for u in users:
                for k, isin in enumerate(r[u], 1):
                    wr.writerow([method, u, k, isin])
        run = subprocess.run([sys.executable, '-B', 'fkn_final_evaluate.py', '--data-dir', str(Path(a.data_dir).resolve()),
                              '--predictions', str(path.resolve())], cwd=s.package, capture_output=True, text=True)
        if run.returncode != 0:
            raise SystemExit(f'evaluator rejected {n}; stopping')
        rep = json.loads(run.stdout)
        per[n] = {u: s.starter.ndcg10(r[u], w.truth.get(u, set()) & allowed) for u in users}
        own = sum(per[n].values()) / len(users)
        off['scores'][n] = {'ndcg_at_10': rep['metrics']['ndcg_at_10'], 'equals_own_scoring': own == rep['metrics']['ndcg_at_10'],
                            'protocol_sha256': rep['protocol_sha256'], 'csv_sha256': sha(path)}
    off['control_csv_equals_submitted'] = off['scores']['rerank_control']['csv_sha256'] == SUBMITTED_SHA
    off['paired_vs_control'] = {n: paired(per[n], per[c], users) for n, c in CONTROLS.items()}
    for n, row in off['scores'].items():
        extra = ''
        if n in CONTROLS:
            p = off['paired_vs_control'][n]
            extra = f"  vs {CONTROLS[n]} {p['mean_delta']:+.6f} ({p['better']}/{p['same']}/{p['worse']})"
        print(f"{n:<28} {row['ndcg_at_10']:.6f}{extra}")
    print(f"control CSV equals submitted team8_final: {off['control_csv_equals_submitted']}; "
          f"target in 11-20 for {head['users_with_target_in_11_20']}; top-20 oracle {head['oracle_top20']:.4f}; flags {flags}")
    sub = Path(a.submission_dir)
    sub.mkdir(parents=True, exist_ok=False)
    path = sub / 'predictions.csv'
    with path.open('w', newline='', encoding='utf-8') as f:
        wr = csv.writer(f)
        wr.writerow(['method', 'user_id', 'rank', 'ISIN'])
        for u in users:
            for k, isin in enumerate(v[best][u], 1):
                wr.writerow(['team8_llm', u, k, isin])
    run = subprocess.run([sys.executable, '-B', 'fkn_final_evaluate.py', '--data-dir', str(Path(a.data_dir).resolve()),
                          '--predictions', str(path.resolve())], cwd=s.package, capture_output=True, text=True)
    if run.returncode != 0:
        raise SystemExit('evaluator rejected the submission file; stopping')
    rep = json.loads(run.stdout)
    sel = summary['selection']
    sel['official'] = {'method': 'team8_llm', 'variant': best, 'rows': 10 * len(users),
                       'ndcg_at_10': rep['metrics']['ndcg_at_10'], 'protocol_sha256': rep['protocol_sha256'],
                       'predictions_sha256': sha(path),
                       'paired_vs_baseline': paired(per[best], per[BASELINE], users),
                       'matched_control': CONTROLS[best],
                       'paired_vs_matched_control': off['paired_vs_control'][best]}
    if best.startswith('rerank_'):
        st = best[len('rerank_'):]
        sel['official']['fallbacks'] = flags[st]['fallback']
        sel['official']['parse_repairs'] = flags[st]['parse_repaired']
        sel['official']['context_limit_errors'] = flags[st]['context_limit_error']
    (sub / 'run.json').write_text(json.dumps(sel['official'], indent=2) + '\n', encoding='utf-8')
    o = sel['official']
    print(f"SUBMISSION team8_llm = {best}: official nDCG@10 {o['ndcg_at_10']}; predictions sha256 {o['predictions_sha256']}; "
          f"vs team8_final {o['paired_vs_baseline']['mean_delta']:+.6f} "
          f"({o['paired_vs_baseline']['better']}/{o['paired_vs_baseline']['same']}/{o['paired_vs_baseline']['worse']})")
    Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(a.summary).write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print('EXPLORE DONE')
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['check', 'run'])
    for x in ('--package-dir', '--data-dir', '--fill-dir', '--rerank-dir', '--knowledge-dir', '--course-dir'):
        p.add_argument(x, required=True)
    for x in ('--rule-file', '--csv-dir', '--submission-dir', '--summary'):
        p.add_argument(x)
    a = p.parse_args()
    if a.command == 'run' and not (a.rule_file and a.csv_dir and a.submission_dir and a.summary):
        p.error('run needs --rule-file, --csv-dir, --submission-dir and --summary')
    s = Setup(a)
    return cmd_check(s) if a.command == 'check' else cmd_run(s)


if __name__ == '__main__':
    sys.exit(main())
