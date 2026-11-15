#!/usr/bin/env python3
"""Render the retained ranking matrix with the new minimum-budget witness.

This renderer reads evidence only. It neither changes historical results nor
performs raw-graph scientific verification; run the domain-sensitivity budget
producer separately to reproduce the new proof and complete assignments.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def source(path, root):
    return {'root': 'package', 'path': path.relative_to(root).as_posix(), 'sha256': sha(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-root', type=Path, required=True)
    parser.add_argument('--budget-results', type=Path,
                        help='Defaults to the packaged domain-sensitivity RESULTS.json')
    parser.add_argument('--out', type=Path, required=True,
                        help='A new output directory outside the reproduction package')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions are required; do not run with -O.')
    root, out = args.package_root.resolve(), args.out.resolve()
    assert root.is_dir()
    assert not out.exists() and not args.out.is_symlink(), 'Output must be new'
    assert not out.is_relative_to(root), 'Output must be outside the package'
    run = root / 'observed_run'
    paths = {m: run / f'ranking/CURRENT_{m}_ADJACENT_NINE.json' for m in 'RTP'}
    data = {m: read(path) for m, path in paths.items()}
    pairs = [(32, 2), (2, 16), (16, 48), (48, 34), (34, 1),
             (1, 50), (50, 18), (18, 5), (5, 63)]
    for rows in data.values():
        assert [(r['A'], r['B']) for r in rows] == pairs
        assert all(r['status'] == r['current_status'] for r in rows)
    assert data['T'][-1]['current_status'] == 'strict_order_certified'
    assert data['T'][-1]['upper_B_minus_A'] == -93
    assert data['P'][-1]['current_status'] == 'unresolved'
    assert data['P'][-1]['upper_B_minus_A'] == 10
    promotion_paths = [run / 'ranking/RESOURCE_PROMOTION.json',
                       run / 'ranking/TP_RESOURCE_PROMOTION.json']
    rp, tp = map(read, promotion_paths)
    assert rp['status'] == tp['status'] == 'passed'
    assert rp['current_summary_sha256'] == sha(paths['R']) == tp['R_summary_unchanged_sha256']
    assert all(tp['summary_hashes'][f'CURRENT_{m}_ADJACENT_NINE.json'] == sha(paths[m])
               for m in 'TP')

    budget_path = (args.budget_results or root /
                   'revision_validation/domain_sensitivity/budget/results/RESULTS.json').resolve()
    assert budget_path.is_relative_to(root), 'Budget evidence must be inside the package'
    budget = read(budget_path)
    assert budget['status'] == 'passed' and budget['model'] == 'R'
    assert (budget['A'], budget['B']) == (48, 34)
    assert budget['minimum_strict_reversal_budget'] == 803
    assert budget['minimum_tie_budget'] == 802
    assert budget['double_gain_matching_size'] == 5
    hist = {int(key): value for key, value in budget['attained_strict_histogram'].items()}
    assert (hist[48], hist[34]) == (1165, 1166)
    ordered = sorted(((count, mask) for mask, count in hist.items() if mask), reverse=True)
    assert [mask for _, mask in ordered[:6]] == [32, 2, 16, 34, 48, 1]
    assert all(ordered[i][0] > ordered[i+1][0] for i in range(5))
    ranks = {mask: 1 + sum(value > count for key, value in hist.items() if key)
             for mask, count in hist.items() if mask}
    target = next(row for row in data['R'] if (row['A'], row['B']) == (48, 34))
    anchor_a, anchor_b = target['A0'], target['B0']
    assert (anchor_a, anchor_b) == (1900, 1093)
    assert anchor_b - anchor_a == budget['anchor_difference_B_minus_A']

    names = {32: 'CHE', 2: 'REP', 16: 'COM', 48: 'COM-CHE', 34: 'REP-CHE',
             1: 'DEV', 50: 'REP-COM-CHE', 18: 'REP-COM', 5: 'DEV-MER', 63: 'All six roles'}
    color = {'strict_order_certified': '#217651', 'reversal_attained': '#af5519',
             'unresolved': '#697581', 'source_order_absent_at_alternative_anchor': '#7759a3'}
    label = {'strict_order_certified': 'Preserved', 'reversal_attained': 'Reversal found',
             'unresolved': 'Unresolved', 'source_order_absent_at_alternative_anchor': 'Anchor differs'}
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'pdf.fonttype': 42})
    fig = plt.figure(figsize=(7.2, 3.08))
    ax = fig.add_axes([.015, .10, .735, .70])
    ax.set_xlim(0, 1)
    ax.set_ylim(-.7, 9.25)
    ax.axis('off')
    for i, row in enumerate(data['R']):
        y = 8-i
        ax.text(0, y, f'{names[row["A"]]} > {names[row["B"]]}', va='center', fontsize=7.6)
        for j, model in enumerate('RTP'):
            status = data[model][i]['current_status']
            ax.text(.495+j*.169, y, label[status], va='center', fontsize=6.35, color=color[status])
    for j, model in enumerate('RTP'):
        ax.text(.495+j*.169, 9.0, model, fontweight='bold', fontsize=8.5)
    fig.text(.019, .858, '(a) Original adjacent top-ten relations', fontweight='bold', fontsize=9)
    right = fig.add_axes([.785, .19, .205, .57])
    right.axis('off')
    right.text(0, .95, 'Configuration', fontsize=6.7)
    right.text(.94, .95, 'Count (rank)', ha='right', fontsize=6.7)
    right.text(0, .77, 'Anchor', fontweight='bold', fontsize=7.4)
    right.text(0, .62, 'COM-CHE', fontsize=7)
    right.text(.94, .62, f'{anchor_a:,} (4th)', ha='right', fontsize=7)
    right.text(0, .48, 'REP-CHE', fontsize=7)
    right.text(.94, .48, f'{anchor_b:,} (5th)', ha='right', fontsize=7)
    right.text(0, .27, 'Optimal completion', fontweight='bold', fontsize=7.4)
    right.text(0, .12, 'REP-CHE', fontsize=7, color='#af5519')
    right.text(.94, .12, f'{hist[34]:,} ({ranks[34]}th)', ha='right', fontsize=7, color='#af5519')
    right.text(0, -.02, 'COM-CHE', fontsize=7, color='#217651')
    right.text(.94, -.02, f'{hist[48]:,} ({ranks[48]}th)', ha='right', fontsize=7, color='#217651')
    fig.text(.777, .858, '(b) R prefix boundary', fontweight='bold', fontsize=9)
    fig.text(.785, .100, f'Minimum budget: {budget["minimum_strict_reversal_budget"]}', fontsize=7)
    fig.text(.785, .058, f'Tie budget: {budget["minimum_tie_budget"]}; gap = {hist[34]-hist[48]}', fontsize=6.7)
    fig.text(.02, .022, 'Anchor differs: the original relation is already absent under that interpretation',
             fontsize=7.2, color='#7759a3')
    fig.text(.02, .95, 'Longest prefix guaranteed uniformly in R, T and P: CHE > REP > COM',
             fontsize=9.1, color='#174f38', fontweight='bold')
    out.mkdir(parents=True)
    pdf, png = out / 'published_rank_guarantees.pdf', out / 'published_rank_guarantees.png'
    fig.savefig(pdf, bbox_inches='tight', pad_inches=.03,
                metadata={'Title': 'Contributor-role ranking guarantees', 'Author': '',
                          'CreationDate': None, 'ModDate': None})
    fig.savefig(png, dpi=220, bbox_inches='tight', pad_inches=.03)
    plt.close(fig)
    record = {
        'schema_version': 1, 'status': 'passed',
        'ranking_sources': {model: source(path, root) for model, path in paths.items()},
        'ranking_promotion_sources': [source(path, root) for path in promotion_paths],
        'budget_source': source(budget_path, root),
        'reporting_status_matrix': [
            {'A': row['A'], 'B': row['B'], **{m: data[m][i]['current_status'] for m in 'RTP'}}
            for i, row in enumerate(data['R'])],
        'status_counts': {m: dict(Counter(r['current_status'] for r in rows)) for m, rows in data.items()},
        'right_panel': {'anchor': {'COM_CHE': anchor_a, 'REP_CHE': anchor_b},
                        'completion': {'COM_CHE': hist[48], 'REP_CHE': hist[34]},
                        'minimum_strict_reversal_budget': budget['minimum_strict_reversal_budget'],
                        'minimum_tie_budget': budget['minimum_tie_budget'],
                        'strict_gap': hist[34]-hist[48]},
        'right_panel_full_nonempty_ranking': [{'mask': mask, 'count': count, 'rank': ranks[mask]}
                                             for count, mask in ordered],
        'raw_graph_evaluation_performed_by_renderer': False,
        'historical_results_modified': False,
        'renderer_sha256': sha(Path(__file__)),
        'environment': {'python': platform.python_version(), 'matplotlib': matplotlib.__version__},
        'outputs': {'published_rank_guarantees.pdf': sha(pdf), 'published_rank_guarantees.png': sha(png)},
    }
    (out / 'FIGURE_DATA.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'right_panel': record['right_panel']}, indent=2))


if __name__ == '__main__':
    main()
