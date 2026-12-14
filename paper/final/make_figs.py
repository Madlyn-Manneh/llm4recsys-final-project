# Regenerates the paper figures from the committed result files.
# Usage: python make_figs.py [REPOSITORY_ROOT]
"""Figures for the final paper, drawn from committed result files.
Usage: python make_figs.py REPO_ROOT   (writes figs/*.pdf next to this script)"""
import json, sys, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
FS = R / 'Madlyn_Manneh/final_session'
llm = json.load(open(FS / 'llm/llm_summary.json'))
dev = json.load(open(FS / 'dev/dev_results.json'))
off = {k: v['ndcg_at_10'] for k, v in llm['official']['scores'].items()}
BLUE, ORANGE, GRAY, LGRAY, INK, INK2 = '#257de0', '#f47230', '#8a8a8a', '#d6d6d6', '#1f1f1f', '#5c5c5c'
plt.rcParams.update({'font.family': 'serif', 'font.size': 7.5, 'axes.edgecolor': '#b0b0b0', 'axes.linewidth': 0.6,
                     'xtick.color': INK2, 'ytick.color': INK, 'axes.labelcolor': INK2, 'pdf.fonttype': 42})
OUT = Path(__file__).resolve().parent / 'figs'
OUT.mkdir(exist_ok=True)
def clean(ax, grid='x'):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis=grid, color='#ececec', linewidth=0.6); ax.set_axisbelow(True)

# Fig 2: official nDCG@10 of LLM variants, baseline, controls
rows = [('RepeatCF: baseline (no LLM)', off['rerank_control'], ORANGE),
        ('RepeatCF-LLMText: Encoder fill (submitted)', off['fill_course'], BLUE),
        ('TF-IDF fill (control for RepeatCF-LLMText)', off['fill_tfidf'], GRAY),
        ('LLM rerank of top 20, structured', off['rerank_structured_history'], BLUE),
        ('LLM rerank of top 20, raw history', off['rerank_raw_history'], BLUE),
        ('Latest buy', 0.5017324973355878, GRAY),
        ('Encoder alone (Qwen rewrites)', off['encoder_course'], BLUE),
        ('Original-text TF-IDF (control)', off['encoder_original'], GRAY),
        ('Popularity', 0.21638089490466908, GRAY),
        ('LLM rerank of 50 CBF candidates, best history arm', 0.191813, BLUE),
        ('CBF order of the same 50 (control)', 0.192016, GRAY)]
fig, ax = plt.subplots(figsize=(7.0, 2.45))
y = range(len(rows))[::-1]
for yy, (lab, v, c) in zip(y, rows):
    ax.barh(yy, v, height=0.62, color=c, edgecolor='white', linewidth=0.8)
    ax.text(v + 0.006, yy, f'{v:.4f}', va='center', fontsize=6.5, color=INK)
ax.set_yticks(list(y)); ax.set_yticklabels([r[0] for r in rows], fontsize=7)
ax.set_xlim(0, 0.6); ax.set_xlabel('Official nDCG@10 (433 users)'); clean(ax)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=BLUE, label='Uses the LLM'), Patch(color=ORANGE, label='Non-LLM baseline'),
                   Patch(color=GRAY, label='Control or reference')], loc='lower right', fontsize=7, frameon=False)
fig.tight_layout(); fig.savefig(OUT / 'fig_official.pdf'); plt.close(fig)

# Fig 3: paired outcomes per user
pv = llm['official']['paired_vs_control']; sb = llm['selection']['official']['paired_vs_baseline']
pairs = [('RepeatCF-LLMText vs baseline', sb),
         ('RepeatCF-LLMText vs TF-IDF fill', pv['fill_course']),
         ('Rerank top 20 (structured) vs baseline', pv['rerank_structured_history']),
         ('Rerank top 20 (raw) vs baseline', pv['rerank_raw_history']),
         ('Encoder alone vs original-text TF-IDF', pv['encoder_course']),
         ('Qwen summary vs raw history (50 CBF)', {'better': 69, 'same': 277, 'worse': 87}),
         ('Own risk profile vs summary only', {'better': 64, 'same': 300, 'worse': 69}),
         ('B1 vs repeat rule on CBF order', {'better': 3, 'same': 423, 'worse': 7})]
fig, ax = plt.subplots(figsize=(7.0, 2.3))
y = list(range(len(pairs)))[::-1]
for yy, (lab, p) in zip(y, pairs):
    left = 0
    for key, col in (('better', BLUE), ('same', LGRAY), ('worse', ORANGE)):
        w = p[key]
        ax.barh(yy, w, left=left, height=0.62, color=col, edgecolor='white', linewidth=0.8)
        if w >= 12: ax.text(left + w / 2, yy, str(w), ha='center', va='center', fontsize=6, color=INK)
        left += w
ax.set_yticks(y); ax.set_yticklabels([f"{p[0]}  ({p[1]['better']}/{p[1]['same']}/{p[1]['worse']})" for p in pairs], fontsize=7)
ax.set_xlim(0, 433); ax.set_xlabel('Users (of 433)'); clean(ax)
ax.legend(handles=[Patch(color=BLUE, label='Better'), Patch(color=LGRAY, label='Same'), Patch(color=ORANGE, label='Worse')],
          loc='upper center', bbox_to_anchor=(0.5, 1.12), ncol=3, fontsize=7, frameon=False)
fig.tight_layout(); fig.savefig(OUT / 'fig_paired.pdf'); plt.close(fig)

# Fig 4: headroom: control, LLM, ceiling for the two candidate pools
head = llm['official']['rerank_headroom']['oracle_top20']
groups = [('50 CBF candidates', 0.192016, 0.191813, 0.359788), ('Baseline top 20', off['rerank_control'], off['rerank_structured_history'], head)]
fig, ax = plt.subplots(figsize=(3.45, 1.9))
x = [0, 1]; wbar = 0.24
for i, (lab, c, l, o) in enumerate(groups):
    for j, (v, col, hatch) in enumerate(((c, GRAY, None), (l, BLUE, None), (o, 'white', '////'))):
        ax.bar(i + (j - 1) * wbar, v, width=wbar * 0.92, color=col, edgecolor=GRAY if hatch else 'white', hatch=hatch, linewidth=0.6)
        ax.text(i + (j - 1) * wbar, v + 0.012, f'{v:.3f}', ha='center', fontsize=6, color=INK)
ax.set_xticks(x); ax.set_xticklabels([g[0] for g in groups]); ax.set_ylabel('Official nDCG@10'); ax.set_ylim(0, 0.88); clean(ax, 'y')
ax.legend(handles=[Patch(color=GRAY, label='Order before the LLM'), Patch(color=BLUE, label='Best LLM rerank'),
                   Patch(facecolor='white', edgecolor=GRAY, hatch='////', label='Best possible order')],
          loc='upper left', fontsize=6, frameon=False)
fig.tight_layout(); fig.savefig(OUT / 'fig_headroom.pdf'); plt.close(fig)

# Fig 5: development windows
cut = ['2021-03-01', '2021-05-01', '2021-07-01']; xl = ['Mar 2021\n(645)', 'May 2021\n(567)', 'Jul 2021\n(397)']
series = [('RepeatCF (baseline)', 'rerank_control', ORANGE, '-'), ('RepeatCF-LLMText (Encoder fill)', 'fill_course', BLUE, '-'),
          ('TF-IDF fill', 'fill_tfidf', GRAY, '--'), ('Rerank top 20, structured', 'rerank_structured_history', BLUE, ':'),
          ('Rerank top 20, raw', 'rerank_raw_history', BLUE, '-.')]
fig, ax = plt.subplots(figsize=(3.45, 2.35))
for lab, k, col, ls in series:
    vals = [llm['development'][c]['ndcg_at_10'][k] for c in cut]
    ax.plot(range(3), vals, ls, color=col, linewidth=1.6, marker='o', markersize=3.5)
    ax.lines[-1].set_label(lab)
ax.legend(fontsize=6, frameon=False, loc='upper right', handlelength=2.6)
ax.set_xticks(range(3)); ax.set_xticklabels(xl, fontsize=6.5); ax.set_xlim(-0.15, 2.15); ax.set_ylabel('Development nDCG@10'); clean(ax, 'y')
fig.tight_layout(); fig.savefig(OUT / 'fig_dev.pdf'); plt.close(fig)

# Fig 6: prefix cap x fill on development (baseline design)
cm = dev['candidate_means']
fills = [('Item-CF', 'itemcf', '#f47230'), ('P3 walk', 'p3', '#00b894'), ('Popularity', 'recentpop', '#008a17'), ('TF-IDF', 'tfidf', '#ee7fac')]
fig, ax = plt.subplots(figsize=(3.45, 1.9))
caps = [10, 7, 5]
for lab, k, col in fills:
    vals = [cm[f'weighted+cap{c}+{k}'] for c in caps]
    ax.plot(range(3), vals, '-', color=col, linewidth=1.6, marker='o', markersize=3.5)
    ax.lines[-1].set_label(lab)
ax.legend(fontsize=6, frameon=False, loc='lower left')
ax.set_xticks(range(3)); ax.set_xticklabels([f'cap {c}' for c in caps]); ax.set_xlim(-0.15, 2.15)
ax.set_xlabel('Maximum length of the repeat prefix'); ax.set_ylabel('Dev. mean nDCG@10'); clean(ax, 'y')
fig.tight_layout(); fig.savefig(OUT / 'fig_caps.pdf'); plt.close(fig)
print('figures written:', sorted(p.name for p in OUT.iterdir()))
print('check values:', round(off['fill_course'],6), round(head,4), sb)
