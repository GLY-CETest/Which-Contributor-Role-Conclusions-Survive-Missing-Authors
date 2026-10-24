#!/usr/bin/env python3
"""Offline supplementary census, route and gain checks; Python 3.9+ stdlib.

--core is a fresh prior-core tree containing its new verification outputs.
--baseline is a fresh extension tree (or its ebce_next_20261010 directory).
--typed is a fresh typed directory or its TYPED_SUPPLY_RAW_REPLAY.json.
--independent contains fresh per_graph.csv and totals.json from compute.py.

Raw graphs are parsed here without importing any research implementation.
Historical quotient_assignments is used only to recheck the historical routing
rule. No quotient construction, endpoint optimization or solver is rerun here.
"""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

TYPES = ('COMMENT', 'COMMIT', 'ISSUE', 'PULL', 'REVIEW')
OWN = {'ISSUE': 2, 'PULL': 1, 'REVIEW': 8}
REACTABLE = set(OWN) | {'COMMENT'}
CODING = 1 | 4 | 8
NONCODING = 2 | 16 | 32
TOP3 = (32, 2, 16)
TOP10 = (32, 2, 16, 48, 34, 1, 50, 18, 5, 63)
ROLE_NAMES = ('developer', 'reporter', 'merger', 'reviewer', 'commenter', 'cheerleader')
BINDINGS = {}
CHECKS = Counter()


def same(actual, expected, label):
    if actual != expected:
        raise AssertionError(f'{label}: actual={actual!r}; expected={expected!r}')
    CHECKS[label.split(':')[0]] += 1


def require(condition, label):
    if not condition:
        raise AssertionError(label)
    CHECKS[label.split(':')[0]] += 1


def load(path, label):
    data = path.read_bytes()
    BINDINGS[label] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    return json.loads(data)


def read_csv(path, label):
    data = path.read_bytes()
    BINDINGS[label] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    return list(csv.DictReader(data.decode('utf-8').splitlines()))


def mask_name(mask):
    return '+'.join(name for i, name in enumerate(ROLE_NAMES) if mask & (1 << i)) or 'ZERO'


def classify(low, high):
    return 'robust_majority' if low > 0 else 'robust_nonmajority' if high <= 0 else 'undecided'


class RawGraph:
    def __init__(self, path):
        raw = load(path, 'graphs/' + path.name)[1]['graphJSON'][1]
        self.name = path.name
        self.digest = BINDINGS['graphs/' + path.name]['sha256']
        self.index = int(path.name.split('__')[0])
        self.address = raw['sortedNodeAddresses']
        self.nodes = {n['index'] for n in raw['nodes']}
        self.kind = {i: self.address[i][3] if self.address[i][2] == 'USERLIKE'
                     else self.address[i][2] for i in self.nodes}
        self.accounts = {i for i in self.nodes if self.kind[i] in {'USER', 'BOT'}}
        self.humans = {i for i in self.accounts if self.kind[i] == 'USER'}
        self.authors = defaultdict(set)
        raw_authors = defaultdict(set)
        self.parents = defaultdict(set)
        self.reactors = defaultdict(set)
        self.merged = set()
        for edge in raw['edges']:
            a, b, rel = edge['srcIndex'], edge['dstIndex'], edge['address'][2]
            if rel == 'AUTHORS':
                raw_authors[b].add(a)
            if a not in self.nodes or b not in self.nodes:
                continue
            if rel == 'AUTHORS':
                self.authors[b].add(a)
            elif rel == 'HAS_PARENT' and self.kind[a] == 'COMMENT' and self.kind[b] in OWN:
                self.parents[a].add(b)
            elif rel == 'REACTS' and a in self.accounts and self.kind[b] in REACTABLE:
                self.reactors[b].add(a)
            elif rel == 'MERGED_AS' and self.kind[a] == 'PULL' and self.kind[b] == 'COMMIT':
                self.merged.add(b)
        self.eligible = {i for i in self.nodes if self.kind[i] in TYPES}
        self.missing = {i for i in self.eligible if not raw_authors[i]}
        self.eligible_types = Counter(self.kind[i] for i in self.eligible)
        self.missing_types = Counter(self.kind[i] for i in self.missing)
        dangling = {i for i in self.eligible if raw_authors[i] and not self.authors[i]}
        require(not dangling, 'raw topology:no dangling-only authors')
        require(all(len(v) <= 1 and v <= self.accounts for v in self.authors.values()),
                'raw topology:single valid known author')
        require(all(len(v) <= 1 for v in self.parents.values()), 'raw topology:one qualifying parent')
        self.comparison_parents = {p for c, pp in self.parents.items()
                                   if self.authors[c] & self.accounts for p in pp if p in self.missing}
        self.comparison_targets = {o for o in self.missing if self.reactors[o]}
        self.comparison = self.comparison_parents | self.comparison_targets

    def direct(self, obj):
        return (4 if obj in self.merged else 1) if self.kind[obj] == 'COMMIT' else OWN.get(self.kind[obj], 0)

    def profiles(self, model):
        """Recompute external-anchor profiles and sound role supports as bit masks."""
        pop = self.accounts if model == 'R' else self.humans
        base, lo, hi = ({u: 0 for u in pop} for _ in range(3))
        for obj in self.eligible:
            known = self.authors[obj] & pop
            possible = pop if obj in self.missing else known
            direct = self.direct(obj)
            if direct:
                for u in known:
                    base[u] |= direct
                    lo[u] |= direct
                for u in possible:
                    hi[u] |= direct
            elif self.kind[obj] == 'COMMENT':
                for parent in self.parents[obj]:
                    pt = self.kind[parent]
                    other = 16 if model == 'R' or pt == 'ISSUE' else 8 if model == 'P' and pt == 'PULL' else 0
                    parent_known = self.authors[parent]
                    for u in possible:
                        if parent in self.missing:
                            hi[u] |= OWN[pt] | other
                            if u in known:
                                base[u] |= other
                        else:
                            role = OWN[pt] if u in parent_known else other if model == 'R' or parent_known else 0
                            hi[u] |= role
                            if u in known:
                                base[u] |= role
                                lo[u] |= role
            if self.kind[obj] in REACTABLE:
                for u in self.reactors[obj] & pop:
                    if obj in self.missing:
                        base[u] |= 32
                        hi[u] |= 32
                    elif u not in self.authors[obj] and (model == 'R' or self.authors[obj]):
                        base[u] |= 32
                        lo[u] |= 32
                        hi[u] |= 32
        require(all(lo[u] & ~base[u] == 0 and base[u] & ~hi[u] == 0 for u in pop),
                'raw support:anchor contained')
        return base, lo, hi


def pair_bounds(base, low, high, missing):
    hist = Counter(base.values())
    support = Counter((base[u], low[u], high[u]) for u in base)
    n = len(base)
    coarse, role = {}, {}
    for a in TOP10:
        for b in range(1, 64):
            if a == b:
                continue
            if a in TOP3:
                coarse[a, b] = hist[b] - hist[a] + 2 * min(missing, hist[a]) + min(max(0, missing - hist[a]), n - hist[a] - hist[b])
            gains = Counter()
            for (anchor, floor, ceiling), count in support.items():
                upper = 1 if floor & ~b == 0 and b & ~ceiling == 0 else -1 if floor == ceiling == a else 0
                gain = upper - (int(anchor == b) - int(anchor == a))
                require(gain in (0, 1, 2), 'role gain:valid range')
                gains[gain] += count
            role[a, b] = hist[b] - hist[a] + 2 * min(missing, gains[2]) + min(max(0, missing - gains[2]), gains[1])
    return coarse, role


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('graphs', 'core', 'baseline', 'typed', 'independent', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    require(sys.version_info >= (3, 9) and not sys.flags.optimize, 'environment:Python >=3.9 without optimization')
    core = args.core.resolve()
    baseline = args.baseline.resolve()
    if (baseline / 'ebce_next_20261010').is_dir():
        baseline /= 'ebce_next_20261010'
    typed_path = args.typed / 'TYPED_SUPPLY_RAW_REPLAY.json' if args.typed.is_dir() else args.typed
    features = load(core / 'structure_budget_verification/VERIFIED_FEATURES.json', 'core/VERIFIED_FEATURES.json')
    feature_map = {(r['index'], r['model']): r for r in features}
    same(set(feature_map), {(i, m) for i in range(100) for m in 'RTP'}, 'fresh core:300 identities')
    minimum = load(core / 'structure_budget_verification/VERIFIED_MINIMUM_BUDGETS.json', 'core/VERIFIED_MINIMUM_BUDGETS.json')
    additions = load(core / 'structure_budget_verification/VERIFIED_FOUR_PAIR_ADDITIONS.json', 'core/VERIFIED_FOUR_PAIR_ADDITIONS.json')
    baseline_nc = load(baseline / 'independent/INDEPENDENT_R_ROWS.json', 'baseline/INDEPENDENT_R_ROWS.json')
    baseline_nc = {r['index']: r for r in baseline_nc}
    same(set(baseline_nc), set(range(100)), 'fresh baseline:100 NC rows')
    typed = load(typed_path, 'typed/TYPED_SUPPLY_RAW_REPLAY.json')
    typed_rows = {(r['index'], m): r for m, rows in typed['rows'].items() for r in rows}
    independent = read_csv(args.independent / 'per_graph.csv', 'independent/per_graph.csv')
    independent = {(int(r['graph'].split('__')[0]), r['model']): r for r in independent}
    independent_totals = load(args.independent / 'totals.json', 'independent/totals.json')
    same(set(typed_rows), set(feature_map), 'fresh typed:300 identities')
    same(set(independent), set(feature_map), 'fresh independent:300 identities')
    paths = sorted(args.graphs.glob('*.json'))
    same(len(paths), 100, 'raw census:100 graphs')
    same({int(p.name.split('__')[0]) for p in paths}, set(range(100)), 'raw census:100 graph identities')
    rows, routes, majorities, nc_rows, typed_checks = [], [], [], [], []
    eligible_total, missing_total = Counter(), Counter()
    coarse_all = {m: Counter() for m in 'RTP'}
    role_all = {m: Counter() for m in 'RTP'}
    for path in paths:
        g = RawGraph(path)
        old = load(core / f'coherent_completions/results/project_{g.index:02d}.json',
                   f'core/coherent_completions/results/project_{g.index:02d}.json')
        same(g.digest, old['source_inventory']['source_sha256'], 'raw route:historical graph hash')
        same(len(g.missing), old['source_inventory']['missing_author_nodes'], 'raw route:missing count')
        same(len(g.comparison), old['source_inventory']['missing_comparison_objects'], 'raw route:comparison count')
        size = int(old['quotient_assignments'])
        route = ('no_missing_author_objects_constant' if not g.missing else
                 'exact_grouped_direct_role_integer_allocation' if not g.comparison and not g.missing_types['COMMENT'] else
                 'exhaustive_author_equivalence_classes' if size <= 1_000_000 else
                 'sound_changed_account_bounds_and_constructive_completion')
        same(route, old['method'], 'raw route:archived routing rule')
        routes.append({'index': g.index, 'graph': path.name, 'sha256': g.digest, 'route': route,
                       'missing_objects': len(g.missing), 'missing_comments': g.missing_types['COMMENT'],
                       'comparison_objects': len(g.comparison),
                       'known_comment_missing_parents': sorted(g.comparison_parents),
                       'reaction_missing_targets': sorted(g.comparison_targets),
                       'historical_quotient_assignments': str(size),
                       'historical_range_exact': old['majority_classification']['range_exact']})
        eligible_total.update(g.eligible_types)
        missing_total.update(g.missing_types)
        rows.append({'index': g.index, 'graph': path.name, 'sha256': g.digest,
                     'eligible_total': len(g.eligible), 'missing_total': len(g.missing),
                     'missing_percent': 100 * len(g.missing) / len(g.eligible) if g.eligible else None,
                     **{f'eligible_{t}': g.eligible_types[t] for t in TYPES},
                     **{f'missing_{t}': g.missing_types[t] for t in TYPES}})
        for model in 'RTP':
            base, lo, hi = g.profiles(model)
            h = Counter(base.values())
            fresh = feature_map[g.index, model]
            same(g.digest, fresh['graph_sha256'], 'fresh core:graph hash')
            same(len(base), fresh['population'], 'fresh core:population')
            same(dict(Counter(mask_name(v) for v in base.values())), fresh['anchor_role_mask_histogram'], 'fresh core:anchor role histogram')
            same(dict(Counter(f'{lo[u]}:{hi[u]}' for u in base)), fresh['floor_ceiling_mask_histogram'], 'fresh core:role support histogram')
            same(dict(g.missing_types), fresh['missing_types'], 'fresh core:missing type census')
            single = sum(v != 0 and v & (v - 1) == 0 for v in base.values())
            multi = sum(v != 0 and v & (v - 1) != 0 for v in base.values())
            d0 = single - multi
            lattice_low = sum(-1 if bin(hi[u]).count('1') >= 2 else 1 if lo[u] else 0 for u in base)
            lattice_high = sum(-1 if bin(lo[u]).count('1') >= 2 else 1 if hi[u] else 0 for u in base)
            combined = [max(d0 - 2 * len(g.missing), lattice_low), min(d0 + 2 * len(g.missing), lattice_high)]
            for key, value in [('D0', d0), ('role_lattice_lower', lattice_low), ('role_lattice_upper', lattice_high),
                               ('combined_bound_lower', combined[0]), ('combined_bound_upper', combined[1])]:
                same(value, fresh[key], 'fresh core:' + key)
            status = classify(*combined)
            require(status == 'undecided' or status == fresh['original_status'], 'majority:sound classification matches')
            majorities.append({'index': g.index, 'model': model, 'D0': d0, 'missing': len(g.missing),
                               'simple_lower': d0 - 2 * len(g.missing), 'simple_upper': d0 + 2 * len(g.missing),
                               'role_lower': combined[0], 'role_upper': combined[1], 'bound_status': status,
                               'certificate_status': fresh['original_status']})
            if model == 'R' and old['majority_classification']['range_exact']:
                exact_status = classify(*old['majority_classification']['sound_margin_range'])
                require(exact_status == 'undecided' or exact_status == status,
                        'majority:historical sharp ranges add no robust classification')
            coarse, role = pair_bounds(base, lo, hi, len(g.missing))
            # Counter.update preserves negative totals; Counter addition would discard them.
            coarse_all[model].update(coarse)
            role_all[model].update(role)
            a, b = h[2], h[16]
            removable = a - sum(lo[u] == hi[u] == 2 for u in base)
            new_com = sum(lo[u] & ~16 == 0 and 16 & ~hi[u] == 0 for u in base) - b
            c = g.missing_types['COMMENT']
            k = sum(g.missing_types[t] for t in ('COMMIT', 'PULL', 'REVIEW'))
            typed_values = {'REP0': a, 'COM0': b, 'REP_removable_capacity': removable,
                            'new_COM_capacity': new_com, 'missing_ISSUE': g.missing_types['ISSUE'],
                            'missing_COMMENT': c, 'missing_coding': k,
                            'old_upper': b - a + min(removable + new_com, len(g.missing)),
                            'issue_excluded_upper': b - a + min(removable + new_com, k + c),
                            'typed_supply_upper': b - a + min(k + c, removable + min(c, new_com))}
            tr, ir = typed_rows[g.index, model], independent[g.index, model]
            same(g.digest, tr['source_sha256'], 'fresh typed:graph hash')
            same(g.digest, ir['sha256'], 'fresh independent:graph hash')
            for key, value in typed_values.items():
                same(value, tr[key], 'typed raw:' + key)
            for key, value in [('population', len(base)), ('a_rep_only', a), ('b_com_only', b),
                               ('missing_total', len(g.missing)), ('typed_upper', typed_values['typed_supply_upper']),
                               ('typed_upper_envelope', typed_values['typed_supply_upper'])]:
                same(int(ir[key]), value, 'independent typed:' + key)
            typed_checks.append({'index': g.index, 'model': model, **typed_values,
                                 'independent_typed_upper': int(ir['typed_upper'])})
            if model == 'R':
                q0 = sum(bool(v & NONCODING) and not v & CODING for v in base.values())
                n0, empty = len(base) - h[0], h[0]
                noncoding = g.missing_types['ISSUE'] + c
                lower, upper = max(0, q0 - k), q0 + min(empty, noncoding)
                br = baseline_nc[g.index]
                same(br['source_sha256'], g.digest, 'fresh NC:graph hash')
                same(br['baseline']['dedicated'], q0, 'fresh NC:anchor numerator')
                same(br['minimum']['dedicated'], lower, 'fresh NC:minimum numerator')
                same(br['maximum']['dedicated'], upper, 'fresh NC:maximum numerator')
                same(br['minimum']['nonempty'], n0 + min(empty, max(0, k - q0)), 'fresh NC:minimum denominator')
                same(br['maximum']['nonempty'], n0 + min(empty, noncoding), 'fresh NC:maximum denominator')
                nc_rows.append({'index': g.index, 'anchor': q0, 'missing': len(g.missing),
                                'count_only_lower': max(0, q0 - len(g.missing)),
                                'count_only_upper': min(len(base), q0 + len(g.missing)),
                                'role_lower': lower, 'role_upper': upper, 'anchor_nonempty': n0,
                                'minimum_nonempty': br['minimum']['nonempty'], 'maximum_nonempty': br['maximum']['nonempty']})
    same(dict(eligible_total), {'COMMENT': 89484, 'COMMIT': 38502, 'ISSUE': 13941, 'PULL': 12312, 'REVIEW': 15567}, 'census:eligible denominators')
    same(dict(missing_total), {'COMMENT': 226, 'COMMIT': 2668, 'ISSUE': 106, 'PULL': 18, 'REVIEW': 19}, 'census:missing numerators')
    same(dict(missing_total), independent_totals['missing_by_type'], 'independent:census totals')
    route_counts = dict(Counter(r['route'] for r in routes))
    same(route_counts, {'no_missing_author_objects_constant': 44, 'exact_grouped_direct_role_integer_allocation': 25,
                        'exhaustive_author_equivalence_classes': 6, 'sound_changed_account_bounds_and_constructive_completion': 25}, 'route:partition')
    same(sum(r['comparison_objects'] for r in routes), 118, 'route:comparison union')
    same([r['index'] for r in routes if not r['missing_comments'] and r['comparison_objects']], [10, 87, 94], 'route:no comment is insufficient')
    outsider_rows, rankings = [], {}
    for model in 'RTP':
        result_dir = baseline / ('analysis' if model == 'R' else f'ranking_sensitivity/{model}')
        parent_coarse = load(result_dir / 'coarse_rank_baseline.json', f'baseline/{model}/coarse_rank_baseline.json')
        parent_role = load(result_dir / 'all_order_bounds.json', f'baseline/{model}/all_order_bounds.json')
        same(dict(coarse_all[model]), {(r['A'], r['B']): r['upper_B_minus_A'] for r in parent_coarse['all_bounds']}, 'ranking:186 count-only pair bounds')
        same(dict(role_all[model]), {(r['A'], r['B']): r['upper_B_minus_A'] for r in parent_role['bounds']}, 'ranking:620 role pair bounds')
        pairs = [(a, b) for a in TOP3 for b in range(1, 64) if b not in TOP3]
        same(len(pairs), 180, 'ranking:outsider comparison denominator')
        before = sum(coarse_all[model][a, b] >= 0 for a, b in pairs)
        after = sum(role_all[model][a, b] >= 0 for a, b in pairs)
        same(before, {'R': 7, 'T': 8, 'P': 11}[model], 'ranking:count-only uncertified')
        same(after, 0, 'ranking:role uncertified')
        for a, b in pairs:
            outsider_rows.append({'model': model, 'A': a, 'B': b,
                                  'count_only_upper_B_minus_A': coarse_all[model][a, b],
                                  'role_upper_B_minus_A': role_all[model][a, b]})
        rankings[model] = {'outsider_pairs': len(pairs), 'count_only_uncertified': before,
                           'role_uncertified': after, 'weakest_role_separation': -max(role_all[model][p] for p in pairs)}
        fresh_name = 'independent/ORDER_BOUND_VERIFICATION.json' if model == 'R' else f'ranking_sensitivity/independent/{model}_VERIFICATION.json'
        verification = load(baseline / fresh_name, f'baseline/{model}/fresh_ranking_verification.json')
        require(verification['top3_membership_certified'], 'fresh baseline:top3 verified')
        if model != 'R':
            same(verification['count_only_uncertified_outsider_pairs'], before, 'fresh baseline:count-only outsider count')
            same(verification['weakest_top3_outsider_separation'], rankings[model]['weakest_role_separation'], 'fresh baseline:weakest separation')
    rmajor = [r for r in majorities if r['model'] == 'R']
    majority = {'simple_robust_majority': sum(r['simple_lower'] > 0 for r in rmajor),
                'simple_robust_nonmajority': sum(r['simple_upper'] <= 0 for r in rmajor),
                'role_robust_majority': sum(r['role_lower'] > 0 for r in rmajor),
                'role_robust_nonmajority': sum(r['role_upper'] <= 0 for r in rmajor),
                'both_answers_attained': sum(r['certificate_status'] == 'both_attained' for r in rmajor),
                'unresolved': sum(r['certificate_status'] == 'unknown' for r in rmajor),
                'historically_sharp_projects': sum(r['historical_range_exact'] for r in routes),
                'additional_robust_classifications_from_historical_sharp_ranges': 0}
    same(list(majority.values()), [69, 13, 70, 16, 13, 1, 75, 0], 'gain:majority stages')
    same(len(minimum), 35, 'minimum:base count')
    same(len(additions), 4, 'minimum:additional count')
    all_certificates = minimum + additions
    same(len({(r['index'], r['model']) for r in all_certificates}), 39, 'minimum:unique identities')
    same(len({r['index'] for r in all_certificates}), 14, 'minimum:graph denominator')
    same(dict(Counter(r['model'] for r in all_certificates)), {'R': 13, 'T': 12, 'P': 14}, 'minimum:model counts')
    for row in all_certificates:
        same(row['budget'], (row['D0'] + 1) // 2, 'minimum:universal lower bound attained')
        require(row['attained_D'] <= 0 and row['D0'] > 0, 'minimum:tie-inclusive target')
        same(row['nonempty_denominator_change'], 0, 'minimum:denominator retained')
        same(row['roles_removed_instances'], 0, 'minimum:no role removal')
    typed_gains = {}
    for model in 'RTP':
        mr = [r for r in typed_checks if r['model'] == model]
        typed_gains[model] = {k: sum(r[k] for r in mr) for k in ('old_upper', 'issue_excluded_upper', 'typed_supply_upper', 'independent_typed_upper')}
        same(typed_gains[model]['old_upper'], role_all[model][2, 16], 'typed:existing bound matches ranking')
        same(typed_gains[model]['typed_supply_upper'], independent_totals['models'][model]['typed_upper'], 'typed:independent total')
        same(typed_gains[model]['typed_supply_upper'], {'R': -18, 'T': -286, 'P': -286}[model], 'gain:typed upper')
        same(typed_gains[model]['old_upper'], typed['model_summary'][model]['old_COM_minus_REP_upper'], 'typed:raw summary old upper')
        same(typed_gains[model]['issue_excluded_upper'], typed['model_summary'][model]['issue_excluded_COM_minus_REP_upper'], 'typed:raw summary issue upper')
        same(typed_gains[model]['typed_supply_upper'], typed['model_summary'][model]['typed_COM_minus_REP_upper'], 'typed:raw summary typed upper')
    same([typed_gains['R'][k] for k in ('old_upper', 'issue_excluded_upper', 'typed_supply_upper')], [89, 15, -18], 'gain:R typed stages')
    nc = {k: sum(r[k] for r in nc_rows) for k in ('count_only_lower', 'count_only_upper', 'role_lower', 'role_upper')}
    nc.update(count_only_positive_projects=sum(r['count_only_lower'] > 0 for r in nc_rows), role_positive_projects=sum(r['role_lower'] > 0 for r in nc_rows))
    same(list(nc.values()), [22535, 25839, 22838, 24459, 89, 89], 'gain:NC interval and positive classifications')
    comparison = {'count_only_COM_minus_COM_CHE_lower': -coarse_all['R'][16, 48],
                  'role_COM_minus_COM_CHE_lower': -role_all['R'][16, 48]}
    same(list(comparison.values()), [-1561, 168], 'gain:COM versus COM-CHE')
    gains = {'majority_R': majority, 'top3_membership': rankings, 'COM_minus_REP_upper': typed_gains,
             'COM_minus_COM_CHE_lower_R': comparison, 'noncoding_R': nc,
             'minimum_certificates': {'model_project_rows': 39, 'distinct_graphs': 14,
                                      'by_model': dict(Counter(r['model'] for r in all_certificates)),
                                      'minimum_target': 'D <= 0, including ties'}}
    census = {'definition': 'Present COMMIT/COMMENT/ISSUE/PULL/REVIEW nodes; missing iff no raw incoming AUTHORS edge before dangling-edge filtering. Counts are graph-object instances.',
              'graphs': 100, 'graphs_with_missing': sum(r['missing_total'] > 0 for r in rows),
              'eligible_total': sum(eligible_total.values()), 'missing_total': sum(missing_total.values()),
              'missing_percent': 100 * sum(missing_total.values()) / sum(eligible_total.values()),
              'by_type': {t: {'eligible': eligible_total[t], 'missing': missing_total[t],
                             'missing_percent': 100 * missing_total[t] / eligible_total[t]} for t in TYPES},
              'dangling_only_authorship_nodes': 0}
    routes_result = {'scope': 'Raw missing/comparison sets recomputed; historical quotient size is a bound input. This rechecks routing, not quotient construction or endpoint optimization.',
                     'graphs': 100, 'route_counts': route_counts,
                     'direct_only_project_ids': [r['index'] for r in routes if r['route'] == 'exact_grouped_direct_role_integer_allocation'],
                     'comparison_union_total': sum(r['comparison_objects'] for r in routes), 'rows': routes}
    summary = {'status': 'passed', 'graphs': 100, 'model_project_rows': 300, 'outsider_pair_rows': 540,
               'scope': 'Fresh independent raw census, anchor/support/ranking/NC recomputation and cross-checks of fresh core and both typed implementations; no endpoint optimizer rerun.',
               'checks': dict(CHECKS), 'gains': gains, 'inputs': BINDINGS}
    outputs = {'missing_denominators.json': census, 'direct_only_routes.json': routes_result,
               'gain_checks.json': gains, 'SUPPLEMENTARY_VERIFICATION.json': summary}
    csv_outputs = {'missing_denominators_per_graph.csv': rows, 'majority_per_graph.csv': majorities,
                   'ranking_outsider_pairs.csv': outsider_rows, 'NC_per_graph.csv': nc_rows,
                   'typed_crosscheck_per_graph.csv': typed_checks}
    args.out.mkdir(parents=True, exist_ok=True)
    require(not any((args.out / name).exists() for name in list(outputs) + list(csv_outputs)),
            'output:fresh destination required')
    for name, value in outputs.items():
        (args.out / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    for name, values in csv_outputs.items():
        with (args.out / name).open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)
    print(json.dumps({'status': 'passed', 'graphs': 100, 'gains': gains}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
