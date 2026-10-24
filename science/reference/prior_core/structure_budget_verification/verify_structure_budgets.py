#!/usr/bin/env python3
"""Independent stdlib raw-graph verification. No imported research implementations.

The set-valued object parser and evaluator extend the separately maintained
predicate_sensitivity/independent_verify_all.py approach. Neither the new
analysis evaluator nor any prior research program is imported or executed.
No optimizer, dynamic program, network call, or scientific-input write occurs.
"""
from collections import Counter, defaultdict
from pathlib import Path
from itertools import combinations, product
from statistics import median
import hashlib
import json
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NEW = ROOT / 'structure_budget_analysis'
ADD = NEW / 'four_pair_addendum'
ROLES = ('developer', 'reporter', 'merger', 'reviewer', 'commenter', 'cheerleader')
OWN = {'ISSUE': 'reporter', 'PULL': 'developer', 'REVIEW': 'reviewer'}
ELIGIBLE = set(OWN) | {'COMMIT', 'COMMENT'}
REACTABLE = set(OWN) | {'COMMENT'}
CODING = {'developer', 'merger', 'reviewer'}
TP = {'T': 'table_issue', 'P': 'prose_pull_review'}
R_STATUS = {'single_majority_in_every_completion': 'robust_majority',
            'no_single_majority_in_any_completion': 'robust_nonmajority',
            'both_majority_answers_attained': 'both_attained',
            'unresolved_with_sound_bounds': 'unknown'}
CHECKS = Counter()
BOUND_INPUTS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    BOUND_INPUTS[str(path.relative_to(ROOT))] = sha(path)
    return json.loads(path.read_text())


def ensure(value, label):
    if not value:
        raise AssertionError(label)
    CHECKS[label.split(':')[0]] += 1


def same(actual, expected, label):
    if actual != expected:
        raise AssertionError(f'{label}\nactual={actual!r}\nexpected={expected!r}')
    CHECKS[label.split(':')[0]] += 1


def save(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def ordered(roles):
    return [r for r in ROLES if r in roles]


def mask(roles):
    return sum(1 << ROLES.index(r) for r in roles)


def counts(profiles):
    sizes = Counter(map(len, profiles.values()))
    single, multi = sizes[1], sum(n for k, n in sizes.items() if k >= 2)
    return {'population': len(profiles), 'nonempty': single + multi,
            'zero_profile': sizes[0], 'single': single, 'multi': multi,
            'cross': sum(bool(p & CODING) and bool(p - CODING) for p in profiles.values()),
            'margin': single - multi}


def classify(bounds):
    return ('robust_majority' if bounds[0] > 0 else
            'robust_nonmajority' if bounds[1] <= 0 else 'undecided')


def walk(value, pointer=''):
    if isinstance(value, dict):
        if isinstance(value.get('assignments'), dict):
            yield pointer, {int(k): v for k, v in value['assignments'].items()}
        for key, child in value.items():
            yield from walk(child, pointer + '/' + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk(child, pointer + '/' + str(index))


class RawGraph:
    def __init__(self, path):
        self.path = path
        graph = read(path)[1]['graphJSON'][1]
        self.address = graph['sortedNodeAddresses']
        self.nodes = {node['index'] for node in graph['nodes']}
        self.kind = {n: self.address[n][3] if self.address[n][2] == 'USERLIKE'
                     else self.address[n][2] for n in self.nodes}
        self.users = {n for n in self.nodes if self.kind[n] == 'USER'}
        self.bots = {n for n in self.nodes if self.kind[n] == 'BOT'}
        self.accounts = self.users | self.bots
        self.authors, raw_authors = defaultdict(set), defaultdict(set)
        self.parents, self.reactors = defaultdict(set), defaultdict(set)
        self.merged = set()
        for edge in graph['edges']:
            a, b, relation = edge['srcIndex'], edge['dstIndex'], edge['address'][2]
            if relation == 'AUTHORS':
                raw_authors[b].add(a)
            if a not in self.nodes or b not in self.nodes:
                continue
            if relation == 'AUTHORS':
                self.authors[b].add(a)
            elif relation == 'HAS_PARENT':
                self.parents[a].add(b)
            elif relation == 'REACTS' and a in self.accounts:
                self.reactors[b].add(a)
            elif relation == 'MERGED_AS' and self.kind[a] == 'PULL':
                self.merged.add(b)
        self.missing = {o for o in self.nodes if self.kind[o] in ELIGIBLE and not raw_authors[o]}
        self.sorted_missing = sorted(self.missing)
        self.external = dict.fromkeys(self.sorted_missing, -1)
        self.comparison = {o for o in self.missing if self.kind[o] in REACTABLE and self.reactors[o]}
        for comment, pp in self.parents.items():
            if self.kind[comment] == 'COMMENT' and self.authors[comment] & self.accounts:
                self.comparison.update(p for p in pp if p in self.missing and self.kind[p] in OWN)
        ensure(all(len(a) <= 1 and a <= self.accounts for a in self.authors.values()), 'topology authors')
        ensure(not any(raw_authors[o] and not self.authors[o] for o in self.nodes if self.kind[o] in ELIGIBLE), 'topology dangling author')
        ensure(not any(self.kind[o] == 'COMMENT' and sum(self.kind[p] in OWN for p in pp) > 1
                       for o, pp in self.parents.items()), 'topology comment parents')
        self.original_authors = {o: frozenset(a) for o, a in self.authors.items() if a}

    def population(self, model):
        return self.accounts if model == 'R' else self.users

    def direct(self, obj):
        if self.kind[obj] == 'COMMIT':
            return 'merger' if obj in self.merged else 'developer'
        return OWN.get(self.kind[obj])

    def other(self, model, parent):
        if model == 'R' or self.kind[parent] == 'ISSUE':
            return 'commenter'
        if model == 'P' and self.kind[parent] == 'PULL':
            return 'reviewer'
        return None

    def evaluate(self, model, assignments):
        pop = self.population(model)
        ensure(set(assignments) == self.missing, 'assignment total missing domain')
        ensure(set(assignments.values()) <= pop | {-1}, 'assignment full account domain')
        # Profiles retain zero-role accounts. Known BOT owners remain owners in T/P.
        profiles = {a: set() for a in pop}

        def owners(obj):
            return {assignments[obj]} if obj in assignments else self.authors[obj]

        for obj in self.nodes:
            writers = owners(obj) & pop
            if self.kind[obj] in OWN or self.kind[obj] == 'COMMIT':
                for actor in writers:
                    profiles[actor].add(self.direct(obj))
            elif self.kind[obj] == 'COMMENT':
                for parent in self.parents[obj]:
                    if self.kind[parent] not in OWN:
                        continue
                    parent_owners = owners(parent)
                    role = self.other(model, parent)
                    for actor in writers:
                        if actor in parent_owners:
                            profiles[actor].add(OWN[self.kind[parent]])
                        elif role and (model == 'R' or parent_owners):
                            profiles[actor].add(role)
            if self.kind[obj] in REACTABLE and (model == 'R' or owners(obj)):
                for actor in (self.reactors[obj] & pop) - owners(obj):
                    profiles[actor].add('cheerleader')
        CHECKS['independent_full_graph_replays'] += 1
        return profiles

    def supports(self, model):
        """Independent local-support union: necessary and possible role sets."""
        pop = self.population(model)
        floor, upper = ({a: set() for a in pop} for _ in range(2))
        for obj in self.nodes:
            known = self.authors[obj] & pop
            possible = pop if obj in self.missing else known
            if self.kind[obj] in OWN or self.kind[obj] == 'COMMIT':
                for actor in possible:
                    upper[actor].add(self.direct(obj))
                for actor in known:
                    floor[actor].add(self.direct(obj))
            elif self.kind[obj] == 'COMMENT':
                for parent in self.parents[obj]:
                    if self.kind[parent] not in OWN:
                        continue
                    for actor in possible:
                        possibilities = set()
                        other = self.other(model, parent)
                        if parent in self.missing:
                            possibilities.add(OWN[self.kind[parent]])
                            if other:
                                possibilities.add(other)
                        elif actor in self.authors[parent]:
                            possibilities.add(OWN[self.kind[parent]])
                        elif other and (model == 'R' or self.authors[parent]):
                            possibilities.add(other)
                        upper[actor].update(possibilities)
                        if actor in known and parent not in self.missing:
                            floor[actor].update(possibilities)
            if self.kind[obj] in REACTABLE:
                for actor in self.reactors[obj] & pop:
                    if obj in self.missing:
                        upper[actor].add('cheerleader')
                    elif actor not in self.authors[obj] and (model == 'R' or self.authors[obj]):
                        upper[actor].add('cheerleader')
                        floor[actor].add('cheerleader')
        return floor, upper


def certificate_summary(g, model, assignment, anchor, minimum=False):
    profiles = g.evaluate(model, assignment)
    base, now = counts(anchor), counts(profiles)
    receivers = sorted(set(assignment.values()) - {-1})
    internal = sorted(o for o, a in assignment.items() if a != -1)
    changed = sorted(a for a in profiles if profiles[a] != anchor[a])
    ensure(set(changed) <= set(receivers), 'recipient locality')
    ensure(abs(now['margin'] - base['margin']) <= 2 * len(receivers), 'universal two per recipient')
    details = [{'actor_index': a, 'actor_type': g.kind[a], 'before': ordered(anchor[a]),
                'after': ordered(profiles[a]), 'added': ordered(profiles[a] - anchor[a]),
                'removed': ordered(anchor[a] - profiles[a]),
                'received_objects': [o for o in internal if assignment[o] == a]} for a in changed]
    transitions = Counter(('+'.join(c['before']) or 'ZERO') + ' -> ' + ('+'.join(c['after']) or 'ZERO') for c in details)
    lower = (base['margin'] + 1) // 2 if base['margin'] > 0 else None
    summary = {'budget': len(internal), 'lower_bound_ceil_D0_over_2': lower,
               'budget_status': 'certified_global_minimum' if now['margin'] <= 0 and len(internal) == lower else 'attained_upper_bound_only',
               'distinct_receiving_accounts': len(receivers), 'changed_accounts': len(changed),
               'internal_object_types': dict(Counter(g.kind[o] for o in internal)),
               'new_direct_role_types': dict(Counter(g.direct(o) for o in internal if g.direct(o))),
               'changed_role_transitions': dict(transitions), 'D0': base['margin'], 'attained_D': now['margin'],
               'anchor_nonempty_denominator': base['nonempty'], 'attained_nonempty_denominator': now['nonempty'],
               'nonempty_denominator_change': now['nonempty'] - base['nonempty'],
               'single_change': now['single'] - base['single'], 'multi_change': now['multi'] - base['multi'],
               'anchor_counts': base, 'attained_counts': now,
               'single_to_multi_accounts': sum(len(c['before']) == 1 and len(c['after']) >= 2 for c in details),
               'zero_to_single_accounts': sum(not c['before'] and len(c['after']) == 1 for c in details),
               'zero_to_multi_accounts': sum(not c['before'] and len(c['after']) >= 2 for c in details),
               'roles_removed_instances': sum(len(c['removed']) for c in details)}
    obj_details = [{'object_index': o, 'object_type': g.kind[o], 'object_address': g.address[o],
                    'recipient_index': assignment[o], 'direct_role': g.direct(o),
                    'comparison_object': o in g.comparison} for o in internal]
    if minimum:
        ensure(base['margin'] > 0 and now['margin'] <= 0, 'minimum certificate flips including tie')
        same(len(internal), lower, 'minimum attained universal lower bound')
        same(len(receivers), len(internal), 'minimum distinct recipients')
        same(len(changed), len(internal), 'minimum every recipient changes')
        ensure(all(g.direct(o) and o not in g.comparison for o in internal), 'minimum safe direct objects')
        ensure(all(len(anchor[a]) == 1 and len(profiles[a]) == 2 and anchor[a] < profiles[a] for a in receivers), 'minimum singleton gains one role')
        ensure(all(g.direct(o) not in anchor[assignment[o]] for o in internal), 'minimum new role absent before')
        same(now['nonempty'], base['nonempty'], 'minimum denominator unchanged')
        same(now['margin'], base['margin'] - 2 * len(internal), 'minimum exact margin decline')
        ensure(all(anchor[a] <= profiles[a] for a in profiles), 'minimum no role removed')
        # Recompute every insertion, independent of the reported final transition.
        running = g.external.copy()
        last = base
        for obj in internal:
            running[obj] = assignment[obj]
            stage = g.evaluate(model, running)
            current = counts(stage)
            same(current['margin'], last['margin'] - 2, 'minimum every insertion minus two')
            same(current['nonempty'], base['nonempty'], 'minimum every insertion denominator')
            ensure(all(anchor[a] <= stage[a] for a in stage), 'minimum every insertion role preservation')
            last = current
    return summary, details, obj_details


def validate_stored_certificate(g, model, cert, anchor, minimum=False):
    assignment = {int(o): a for o, a in cert['assignments'].items()}
    summary, details, objects = certificate_summary(g, model, assignment, anchor, minimum)
    same(summary, cert['summary'], 'stored certificate all statistics')
    same(details, cert['changed_account_details'], 'stored certificate all role transitions')
    same(objects, cert['internal_object_details'], 'stored certificate all objects')
    same(sorted(set(assignment.values()) - {-1}), cert['receiving_accounts'], 'stored certificate recipients')
    return assignment, summary


def hall_capacity(objects, singletons):
    """Hall deficiency over all role-class subsets, without a matching solver."""
    supply, demand = sum(objects.values()), sum(singletons.values())
    capacity = supply
    for size in range(1, 7):
        for subset in combinations(ROLES, size):
            selected = sum(objects[r] for r in subset)
            # Neighbors are singleton roles different from at least one chosen class.
            neighbors = sum(v for r, v in singletons.items() if any(r != chosen for chosen in subset))
            capacity = min(capacity, supply - selected + neighbors)
    return capacity


def main():
    start = time.time()
    data = read(NEW / 'PROJECT_FEATURES.json')
    rows = {(r['index'], r['model']): r for r in data}
    same(set(rows), {(i, m) for i in range(100) for m in 'RTP'}, 'all 300 unique row identities')
    budgets = {(r['index'], r['model']): r for r in read(NEW / 'SENSITIVE_BUDGETS.json')}
    pools = {(r['index'], r['model']): r for r in read(NEW / 'CERTIFICATE_POOL_CENSUS.json')}
    prior_tp = {r['index']: r for r in read(ROOT / 'predicate_sensitivity/per_project.json')}
    capsules = read(ROOT / 'coherent_completions/DECISIVE_CAPSULES.json')
    original_ablation = {r['index']: r for r in read(NEW / 'ORIGINAL_BOUND_FAMILY_ABLATION.json')}
    original_summary = read(NEW / 'SUMMARY.json')
    recorded_coverage = read(NEW / 'INCREMENTAL_COVERAGE.json')
    add_summary = read(ADD / 'SUMMARY.json')
    add_selection = read(ADD / 'SELECTION_FROM_ALL_UNKNOWNS.json')
    # Derived scientific allowlist, including all fixed graphs and executable code.
    hashes = read(ROOT / 'SCIENTIFIC_INPUT_MANIFEST.json')
    for path, meta in hashes.items():
        actual = ROOT / path
        same(sha(actual), meta['sha256'], 'scientific input hash')
        same(actual.stat().st_size, meta['bytes'], 'scientific input byte size')
        BOUND_INPUTS[path] = meta['sha256']
    manifest_counts = {'SCIENTIFIC_INPUT_MANIFEST.json': len(hashes)}
    verified_features, verified_budgets, zero_probes, bot_examples = [], [], [], []
    verified_additions = []
    coverage = {m: defaultdict(lambda: defaultdict(list)) for m in 'RTP'}
    original_route = defaultdict(lambda: defaultdict(list))
    graphs = sorted((ROOT / 'public_graphs_pinned/graphs').glob('*.json'))
    same(len(graphs), 100, 'exact graph count')
    for path in graphs:
        idx = int(path.name.split('__')[0])
        g = RawGraph(path)
        previous_path = ROOT / f'coherent_completions/results/project_{idx:02d}.json'
        prior = read(previous_path)
        same(sha(path), prior['source_inventory']['source_sha256'], 'graph matches frozen R hash')
        same(sha(path), prior_tp[idx]['graph_sha256'], 'graph matches frozen TP hash')
        same(len(g.missing), prior['source_inventory']['missing_author_nodes'], 'missing census R')
        same(len(g.missing), prior_tp[idx]['missing_objects'], 'missing census TP')
        same(dict(Counter(g.kind[o] for o in g.missing)), prior['source_inventory']['missing_types'], 'missing type census')
        same(len(g.comparison), prior['source_inventory']['missing_comparison_objects'], 'comparison census')
        for model in 'RTP':
            label = f'{idx}/{model}'
            row = rows[idx, model]
            anchor = g.evaluate(model, g.external)
            base = counts(anchor)
            floor, upper = g.supports(model)
            ensure(all(floor[a] <= anchor[a] <= upper[a] for a in anchor), 'anchor support inclusion')
            # Enumerate possible cardinalities per account rather than copying the closed forms.
            possible_scores = [[0 if size == 0 else 1 if size == 1 else -1
                                for size in range(len(floor[a]), len(upper[a]) + 1)] for a in anchor]
            lattice = [sum(min(s) for s in possible_scores), sum(max(s) for s in possible_scores)]
            n, m, d0 = len(anchor), len(g.missing), base['margin']
            simple = [d0 - 2*m, d0 + 2*m]
            combined = [max(simple[0], lattice[0]), min(simple[1], lattice[1])]
            if model == 'R':
                old = prior['majority_classification']
                status = R_STATUS[old['status']]
                old_range, old_exact = old['sound_margin_range'], old['range_exact']
                for k, p in [('margin', 'single_minus_multi'), ('single', 'single'), ('multi', 'multi'), ('nonempty', 'nonempty')]:
                    same(base[k], prior['baseline'][p], 'R anchor frozen counts')
            else:
                old = prior_tp[idx]['models'][TP[model]]
                status = old['majority_status']
                old_range = [max(lattice[0], d0-2*min(n,m)), min(lattice[1], d0+2*min(n,m))]
                old_exact = False
                same(base, old['all_external_anchor'], 'TP anchor frozen counts')
                same(counts(floor), old['observed_positive'], 'TP floor frozen counts')
                same(old_range, [old['margin_sound_lower'], old['margin_sound_upper']], 'TP frozen sound bounds')
            stage = ('simple_2m' if classify(simple) != 'undecided' else
                     'role_floor_ceiling' if classify(combined) != 'undecided' else
                     'not_decided_by_simple_or_role_bounds')
            if stage.startswith('not_decided') and model == 'R' and old_exact and classify(old_range) != 'undecided':
                stage = 'exact_direct_allocation' if prior['method'] == 'exact_grouped_direct_role_integer_allocation' else 'exact_mixed_enumeration'
            if stage.startswith('not_decided') and classify(old_range) != 'undecided':
                stage = 'prior_other_sound_bound'
            safe = [o for o in g.missing if g.direct(o) and o not in g.comparison]
            direct = Counter(g.direct(o) for o in safe)
            singles = Counter(next(iter(p)) for p in anchor.values() if len(p) == 1)
            expected = {'population': n, 'anchor_nonempty': base['nonempty'], 'anchor_single': base['single'],
                        'anchor_multi': base['multi'], 'anchor_zero': base['zero_profile'], 'D0': d0,
                        'anchor_single_fraction': base['single']/base['nonempty'] if base['nonempty'] else None,
                        'missing_objects': m, 'missing_types': dict(Counter(g.kind[o] for o in g.missing)),
                        'missing_comparison_objects': len(g.comparison), 'D0_over_2m': d0/(2*m) if m else None,
                        'simple_2m_lower': simple[0], 'simple_2m_upper': simple[1],
                        'role_lattice_lower': lattice[0], 'role_lattice_upper': lattice[1],
                        'combined_bound_lower': combined[0], 'combined_bound_upper': combined[1],
                        'original_bound_lower': old_range[0], 'original_bound_upper': old_range[1], 'original_bound_exact': old_exact,
                        'fixed_nonempty': sum(bool(p) for p in floor.values()), 'fixed_multi': sum(len(p)>=2 for p in floor.values()),
                        'guaranteed_single_by_lattice': sum(bool(floor[a]) and len(upper[a])==1 for a in anchor),
                        'single_potentially_convertible_by_lattice': sum(len(anchor[a])==1 and len(upper[a])>=2 for a in anchor),
                        'safe_direct_objects': len(safe), 'safe_direct_pool_by_role': dict(direct),
                        'safe_direct_eligible_singletons_by_role': {r: base['single']-singles[r] for r in direct},
                        'safe_direct_eligible_singletons_union': sum(len(p)==1 and any(r not in p for r in direct) for p in anchor.values()),
                        'safe_direct_distinct_singleton_conversion_capacity': hall_capacity(direct,singles),
                        'single_role_distribution': dict(singles),
                        'anchor_role_mask_histogram': dict(Counter('+'.join(ordered(p)) or 'ZERO' for p in anchor.values())),
                        'floor_ceiling_mask_histogram': dict(Counter(f'{mask(floor[a])}:{mask(upper[a])}' for a in anchor)),
                        'graph_sha256': sha(path), 'original_status': status, 'first_deciding_stage': stage,
                        'original_method_R': prior['method'], 'index': idx, 'model': model, 'repo': prior_tp[idx]['repo']}
            same(expected, row, 'all project feature fields:' + label)
            verified_features.append(expected)
            coverage[model][status][stage].append({'index': idx, 'repo': row['repo']})
            if model == 'R':
                nlo, nhi = max(expected['fixed_nonempty'], base['nonempty']-m), min(n, base['nonempty']+m)
                mlo, mhi = max(expected['fixed_multi'], base['multi']-m), min(n, base['multi']+m)
                aggregate = [max(-n,d0-2*m,nlo-2*mhi),min(n,d0+2*m,nhi-2*mlo)]
                old_stage = ('simple_2m' if classify(simple) != 'undecided' else
                             'original_aggregate_fixed_evidence' if classify(aggregate) != 'undecided' else
                             'existing_exact' if old_exact and classify(old_range) != 'undecided' else 'undecided_by_bounds')
                same({'index': idx, 'repo': row['repo'], 'original_status': status,
                      'aggregate_lower': aggregate[0], 'aggregate_upper': aggregate[1],
                      'first_stage_original_bound_family': old_stage,
                      'first_stage_retrospective_role_lattice': stage}, original_ablation[idx], 'original ablation row')
                original_route[status][old_stage].append(idx)
            candidates = []
            for pointer, aa in walk(prior):
                ensure(set(aa.values()) <= g.accounts | {-1}, 'prior recipients valid R domain')
                if model != 'R':
                    aa = {o: a if a in g.users else -1 for o, a in aa.items()}
                candidates.append((str(previous_path.relative_to(ROOT))+pointer, aa,
                                   'existing_R' if model=='R' else 'existing_R_mapped_as_previous_TP'))
            if model == 'R':
                for ci, capsule in enumerate(capsules):
                    if capsule['repo'] != row['repo']:
                        continue
                    prefix = f'coherent_completions/DECISIVE_CAPSULES.json/{ci}'
                    if 'observed_owner_assignments' in capsule:
                        aa = g.external | {int(o): a for o,a in capsule['observed_owner_assignments'].items()}
                        candidates.append((prefix+'/observed_owner_assignments', aa, 'existing_R_capsule_with_explicit_external_default'))
                    for pointer, aa in walk(capsule):
                        candidates.append((prefix+pointer,aa,'existing_R_capsule'))
            else:
                saved_path = ROOT / f'predicate_sensitivity/witnesses/{idx:02d}_{TP[model]}.json'
                for pointer, aa in walk(read(saved_path)):
                    candidates.append((str(saved_path.relative_to(ROOT))+pointer,aa,'existing_TP_stored'))
            unique = {}
            for source, aa, kind in candidates:
                key = tuple(aa[o] for o in g.sorted_missing)
                if key not in unique:
                    profiles = g.evaluate(model,aa)
                    ensure(all(floor[a] <= profiles[a] <= upper[a] for a in anchor), 'certificate support inclusion')
                    ensure({a for a in anchor if profiles[a]!=anchor[a]} <= set(aa.values())-{-1}, 'pool recipient locality')
                    cc = counts(profiles)
                    ensure(combined[0] <= cc['margin'] <= combined[1], 'pool sound bounds')
                    unique[key] = {'sources': [], 'kinds': [], 'budget': sum(a!=-1 for a in aa.values()), 'counts': cc}
                unique[key]['sources'].append(source)
                unique[key]['kinds'].append(kind)
            same({'index':idx,'repo':row['repo'],'model':model,'certificate_sources':len(candidates),
                  'unique_assignments':len(unique),'candidates':list(unique.values())},pools[idx,model], 'all certificate pool data')
            extremes = [min(c['counts']['margin'] for c in unique.values()),max(c['counts']['margin'] for c in unique.values())]
            same(extremes,[old['attained_margin_min'],old['attained_margin_max']], 'frozen attained extrema')
            derived_status = classify(combined)
            if derived_status == 'undecided':
                derived_status = 'both_attained' if extremes[0]<=0<extremes[1] else 'unknown'
            same(derived_status,status,'frozen status independently justified')
            if status == 'both_attained':
                wpath = NEW / budgets[idx,model]['certificate_file']
                stored = read(wpath)
                same(stored['source_graph_sha256'],sha(path),'base witness graph hash')
                aa, es = validate_stored_certificate(g,model,stored['existing_smallest_budget'],anchor)
                flips = [(key,c) for key,c in unique.items() if c['counts']['margin']<=0]
                chosen_key, chosen = min(flips,key=lambda v:(v[1]['budget'],v[0],sorted(v[1]['sources'])[0]))
                same(tuple(aa[o] for o in g.sorted_missing),chosen_key,'smallest existing pool witness tie break')
                same(stored['existing_smallest_budget']['source_paths'],sorted(chosen['sources']),'existing source pointers')
                current, actual_log, passes = aa.copy(), [], 0
                while True:
                    passes += 1
                    removed = False
                    for obj in sorted((o for o in current if current[o]!=-1),reverse=True):
                        actor = current[obj]
                        trial = current | {obj:-1}
                        d = counts(g.evaluate(model,trial))['margin']
                        accept = d<=0
                        actual_log.append({'pass':passes,'object_index':obj,'previous_recipient':actor,
                                           'trial_margin':d,'accepted_removal':accept})
                        if accept:
                            current, removed = trial, True
                    if not removed:
                        break
                same(actual_log,stored['pruning_log'],'every deterministic pruning decision')
                same(passes,stored['pruning_passes'],'pruning passes')
                final, fs = validate_stored_certificate(g,model,stored['deterministically_pruned'],anchor,True)
                same(current,final,'pruned exact assignment')
                for k,v in fs.items():
                    same(v,budgets[idx,model][k],'budget row replay fields')
                same(budgets[idx,model]['removed_by_pruning'],es['budget']-fs['budget'],'budget reduction')
                verified_budgets.append({'index':idx,'model':model,'repo':row['repo'],**fs})
            zero = sorted(a for a,p in anchor.items() if not p)
            if zero and g.missing:
                obj, actor = g.sorted_missing[0], zero[0]
                probe = g.external | {obj:actor}
                profiles = g.evaluate(model,probe)
                same(len(profiles),n,'zero recipient population retained')
                ensure(all(floor[a] <= profiles[a] <= upper[a] for a in anchor),'zero recipient support inclusion')
                ensure({a for a in anchor if profiles[a]!=anchor[a]}<={actor},'zero recipient locality')
                zero_probes.append({'index':idx,'model':model,'actor':actor,'object':obj,'after':ordered(profiles[actor]),'D':counts(profiles)['margin']})
            if model != 'R':
                for obj, pp in g.parents.items():
                    if g.kind[obj]!='COMMENT' or not (g.authors[obj]&g.users):
                        continue
                    for parent in pp:
                        role = g.other(model,parent) if g.kind[parent] in OWN else None
                        if role and g.authors[parent]&g.bots:
                            for actor in g.authors[obj]&g.users:
                                ensure(role in anchor[actor],'known BOT author witnesses otherness')
                                bot_examples.append({'index':idx,'model':model,'comment':obj,'parent':parent,'actor':actor,'role':role})
            if (idx,model) in {(46,'T'),(46,'P'),(85,'T'),(85,'P')}:
                cert = read(ADD / f'{idx:02d}_{model}_NEW_CERTIFICATE.json')
                same(cert['old_classification'],status,'addendum retains old unknown')
                same(status,'unknown','addendum old status actually unknown')
                aa, stats = validate_stored_certificate(g,model,cert['complete_witness'],anchor,True)
                running, used, steps, prev = g.external.copy(), set(), [], base
                for obj in g.sorted_missing:
                    role = g.direct(obj)
                    if not role or obj in g.comparison:
                        continue
                    eligible = sorted(a for a in anchor if a not in used and len(anchor[a])==1 and role not in anchor[a])
                    if not eligible:
                        continue
                    actor=eligible[0]
                    running[obj]=actor
                    used.add(actor)
                    pp=g.evaluate(model,running)
                    cc=counts(pp)
                    steps.append({'object_index':obj,'object_type':g.kind[obj],'recipient_index':actor,'direct_role':role,
                                  'previous_D':prev['margin'],'new_D':cc['margin'],'delta_D':cc['margin']-prev['margin'],
                                  'nonempty':cc['nonempty'],'no_role_removed':all(anchor[a]<=pp[a] for a in anchor),
                                  'single_receiver_became_two_role':len(pp[actor])==2})
                    prev=cc
                    if cc['margin']<=0:
                        break
                same(running,aa,'addendum exact predetermined construction')
                same(steps,cert['full_graph_step_replays'],'addendum every incremental replay')
                same(cert['source_graph_sha256'],sha(path),'addendum graph hash')
                same(cert['selection_safe_capacity'],expected['safe_direct_distinct_singleton_conversion_capacity'],'addendum screen capacity')
                ensure(cert['success'] and cert['failure'] is None and cert['new_classification']=='both_attained','addendum success meaning')
                summary_row=next(r for r in add_summary['results'] if (r['index'],r['model'])==(idx,model))
                for k,v in stats.items():
                    same(v,summary_row[k],'addendum all summary statistics')
                verified_additions.append({'index':idx,'model':model,'old_status':status,'new_status':'both_attained',**stats})
        same({o:frozenset(a) for o,a in g.authors.items() if a},g.original_authors,'known authors unchanged in every replay')
        print(f'Verified project {idx:02d}: R/T/P features, bounds, pool, and applicable certificates',flush=True)
    normalized={m:{cat:{'count':sum(len(v) for v in by.values()),'incremental_stages':{
                   stage:{'count':len(projects),'project_ids':[p['index'] for p in projects],'projects':projects}
                   for stage,projects in by.items()}} for cat,by in cats.items()} for m,cats in coverage.items()}
    same(normalized,recorded_coverage,'exact all-category coverage IDs and names')
    counts_coverage={m:{cat:{stage:len(ids) for stage,ids in stages.items()} for cat,stages in cats.items()} for m,cats in coverage.items()}
    same(counts_coverage,original_summary['coverage_counts'],'coverage summary')
    unknown=[{k:r[k] for k in ('index','repo','model','D0','missing_objects','safe_direct_distinct_singleton_conversion_capacity')}
             for r in verified_features if r['original_status']=='unknown']
    selected=[[r['index'],r['model']] for r in unknown if r['D0']>0 and r['safe_direct_distinct_singleton_conversion_capacity']>=(r['D0']+1)//2]
    same({'all_frozen_unknowns':unknown,'selected_pairs':selected},add_selection,'screen covers every frozen unknown')
    same(selected,[[46,'T'],[46,'P'],[85,'T'],[85,'P']],'exact four additions selected')
    updated={m:{cat:sorted(r['index'] for r in verified_features if r['model']==m and
             ('both_attained' if [r['index'],m] in selected else r['original_status'])==cat)
             for cat in ('robust_majority','robust_nonmajority','both_attained','unknown')} for m in 'RTP'}
    same(updated,add_summary['updated_project_id_sets'],'all updated partition IDs')
    same({m:{cat:len(ids) for cat,ids in cats.items()} for m,cats in updated.items()},add_summary['updated_partition_counts'],'updated partition counts')
    same(sorted(set.intersection(*(set(updated[m]['both_attained']) for m in 'RTP'))),add_summary['common_sensitive_ids'],'updated common sensitive IDs')
    same(Counter(r['model'] for r in verified_budgets),Counter({'R':13,'T':10,'P':12}),'exact 35 base minimum certificates')
    same(Counter(r['model'] for r in verified_additions),Counter({'T':2,'P':2}),'exact four addendum certificates')
    for model in 'RTP':
        same(recorded_coverage[model]['robust_majority']['incremental_stages']['role_floor_ceiling']['project_ids'],[27],'airtap only new role-bound majority')
        same(len(recorded_coverage[model]['robust_majority']['incremental_stages']['simple_2m']['project_ids']),69,'69 simple majority IDs')
    same(original_route['robust_majority']['existing_exact'],[27],'original route exact increment airtap only')
    same(len(original_route['robust_majority']['simple_2m']),69,'original route simple majority count')
    ensure(not original_route['robust_majority'].get('original_aggregate_fixed_evidence'),'original route no aggregate majority increment')
    for values in product(range(3),repeat=6):
        low=sum(v==2 for v in values)
        high=sum(v>0 for v in values)
        scores=[0 if n==0 else 1 if n==1 else -1 for n in range(low,high+1)]
        same(min(scores),-1 if high>=2 else 1 if low else 0,'exhausted lattice lower formula')
        same(max(scores),-1 if low>=2 else 1 if high else 0,'exhausted lattice upper formula')
    for path, digest in BOUND_INPUTS.items():
        same(sha(ROOT/path),digest,'all input bytes unchanged after verification')
    save('VERIFIED_FEATURES.json',verified_features)
    save('VERIFIED_MINIMUM_BUDGETS.json',verified_budgets)
    save('VERIFIED_FOUR_PAIR_ADDITIONS.json',verified_additions)
    save('VERIFIED_COVERAGE.json',normalized)
    save('VERIFIED_ORIGINAL_R_ABLATION.json',original_route)
    save('ZERO_PROFILE_DOMAIN_PROBES.json',zero_probes)
    save('KNOWN_BOT_OTHERNESS_WITNESSES.json',bot_examples)
    save('INPUT_BINDINGS.json',BOUND_INPUTS)
    summary={'status':'passed','scope':'Independent set-valued raw-graph evaluator; no analysis evaluator import; no optimizer or new data',
             'checks':dict(CHECKS),'source_projects':100,'model_project_rows':300,'base_minimum_certificates':35,
             'new_separate_minimum_certificates':4,'input_manifests_verified':manifest_counts,
             'scientific_manifest_files_verified':len(hashes),
             'input_files_bound_and_unchanged':len(BOUND_INPUTS),
             'zero_profile_recipient_domain_probes':len(zero_probes),'known_bot_otherness_examples':len(bot_examples),
             'base_partition_counts':{m:{cat:c['count'] for cat,c in cats.items()} for m,cats in normalized.items()},
             'updated_partition_counts':add_summary['updated_partition_counts'],
             'updated_unknown_ids':{m:cats['unknown'] for m,cats in updated.items()},
             'retrospective_robust_majority_route':[69,1,0],'original_R_robust_majority_route':[69,0,1],
             'all_minima_attain_universal_lower_bound':True,'all_minimum_witnesses_preserve_nonempty_denominator_and_existing_roles':True,
             'elapsed_seconds':round(time.time()-start,3),'verifier_sha256':sha(Path(__file__)),
             'limitations':['Conditional admissible completions, not recovered authors or error rates.',
                            'Minimum target is D<=0 including ties; not a claim about the D<0 minimum.',
                            'Recorded original exact endpoint ranges are provenance-bound; no original optimizer is rerun.',
                            'All current majority classifications independently follow sound role bounds or explicit witnesses; unknown labels mean no classification by these certificates.']}
    save('VERIFICATION_SUMMARY.json',summary)
    print(json.dumps(summary,indent=2,sort_keys=True),flush=True)


if __name__=='__main__':
    main()
