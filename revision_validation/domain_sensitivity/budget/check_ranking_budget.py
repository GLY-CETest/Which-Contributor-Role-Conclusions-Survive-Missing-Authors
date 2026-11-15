#!/usr/bin/env python3
"""Verify the R fourth/fifth minimum and a Commit-only sensitivity domain.

Reads all 100 SHA256-pinned graphs; writes only a new output directory.
No input download, Git mutation, solver installation, or probability model.
"""
from pathlib import Path
from collections import defaultdict, Counter
import argparse
import csv
import hashlib
import json
import sys
import time

sys.dont_write_bytecode = True

OWN = {'ISSUE': 2, 'PULL': 1, 'REVIEW': 8}
ROLE_BITS = {'developer': 1, 'reporter': 2, 'merger': 4,
             'reviewer': 8, 'commenter': 16, 'cheerleader': 32}
CSV_BITS = {'DEV': 1, 'REP': 2, 'MER': 4, 'REV': 8, 'COM': 16, 'REA': 32}
A, B = 48, 34

def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def score(mask):
    return int(mask == B) - int(mask == A)

def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')

class DecodedInput:
    """Give the retained evaluator explicit UTF-8 text on every platform."""
    def __init__(self, text):
        self.text = text
    def read_text(self):
        return self.text

class Graph:
    """Actor-oriented R evaluation and sound account envelopes from raw edges."""
    def __init__(self, text):
        raw = json.loads(text)[1]['graphJSON'][1]
        self.address = raw['sortedNodeAddresses']
        self.nodes = {r['index'] for r in raw['nodes']}
        self.kind = {i: self.address[i][3] if self.address[i][2] == 'USERLIKE'
                     else self.address[i][2] for i in self.nodes}
        self.authors, self.parents, self.actions = defaultdict(set), defaultdict(set), defaultdict(list)
        self.merged = set()
        raw_authored = set()
        for edge in raw['edges']:
            u, o, kind = edge['srcIndex'], edge['dstIndex'], edge['address'][2]
            if kind == 'AUTHORS':
                raw_authored.add(o)
            if u not in self.nodes or o not in self.nodes:
                continue
            if kind == 'AUTHORS':
                self.authors[o].add(u)
                self.actions[u].append((o, kind))
            elif kind == 'REACTS':
                self.actions[u].append((o, kind))
            elif kind == 'HAS_PARENT':
                self.parents[u].add(o)
            elif kind == 'MERGED_AS' and self.kind[u] == 'PULL':
                self.merged.add(o)
        self.population = sorted(u for u in self.nodes if self.kind[u] in {'USER', 'BOT'})
        self.missing = sorted(o for o in self.nodes if self.kind[o] in set(OWN) | {'COMMIT', 'COMMENT'} and o not in raw_authored)
        self.missing_set = set(self.missing)

    def direct(self, obj):
        return (4 if obj in self.merged else 1) if self.kind[obj] == 'COMMIT' else OWN.get(self.kind[obj], 0)

    def actor(self, u, assignment, received):
        def owns(o):
            return assignment.get(o, -1) == u if o in self.missing_set else u in self.authors[o]
        mask = 0
        for obj, edge in self.actions[u] + [(o, 'AUTHORS') for o in received]:
            if edge == 'REACTS':
                if self.kind[obj] in set(OWN) | {'COMMENT'} and not owns(obj):
                    mask |= 32
            elif self.kind[obj] == 'COMMENT':
                for parent in self.parents[obj]:
                    if self.kind[parent] in OWN:
                        mask |= OWN[self.kind[parent]] if owns(parent) else 16
            else:
                mask |= self.direct(obj)
        return mask

    def evaluate(self, assignment):
        assert set(assignment) == self.missing_set
        assert all(u == -1 or u in self.population for u in assignment.values())
        received = defaultdict(list)
        for obj, actor in assignment.items():
            received[actor].append(obj)
        return {u: self.actor(u, assignment, received[u]) for u in self.population}

    def envelopes(self):
        lower = {u: 0 for u in self.population}
        upper = dict(lower)
        for u in self.population:
            for obj, edge in self.actions[u]:
                if edge == 'AUTHORS':
                    lower[u] |= self.direct(obj)
                    if self.kind[obj] == 'COMMENT':
                        for parent in self.parents[obj]:
                            if self.kind[parent] not in OWN:
                                continue
                            if parent in self.missing_set:
                                upper[u] |= OWN[self.kind[parent]] | 16
                            else:
                                lower[u] |= OWN[self.kind[parent]] if u in self.authors[parent] else 16
                elif self.kind[obj] in set(OWN) | {'COMMENT'}:
                    if obj in self.missing_set:
                        upper[u] |= 32
                    elif u not in self.authors[obj]:
                        lower[u] |= 32
        direct_supply = 0
        for obj in self.missing:
            direct_supply |= self.direct(obj)
        for u in self.population:
            upper[u] |= direct_supply
        for obj in self.missing:
            if self.kind[obj] != 'COMMENT':
                continue
            for parent in self.parents[obj]:
                if self.kind[parent] not in OWN:
                    continue
                for u in self.population:
                    if parent in self.missing_set:
                        upper[u] |= OWN[self.kind[parent]] | 16
                    else:
                        upper[u] |= OWN[self.kind[parent]] if u in self.authors[parent] else 16
        return lower, {u: upper[u] | lower[u] for u in self.population}

def matching_and_cover(edges):
    owner = {}
    def augment(obj, seen):
        for u in edges[obj]:
            if u in seen:
                continue
            seen.add(u)
            if u not in owner or augment(owner[u], seen):
                owner[u] = obj
                return True
        return False
    for obj in sorted(edges):
        augment(obj, set())
    matching = {o: u for u, o in owner.items()}
    left, right = set(edges) - set(matching), set()
    stack = list(left)
    while stack:
        obj = stack.pop()
        for u in edges[obj]:
            if matching.get(obj) == u or u in right:
                continue
            right.add(u)
            if u in owner and owner[u] not in left:
                left.add(owner[u])
                stack.append(owner[u])
    cover_left = set(edges) - left
    assert all(o in cover_left or u in right for o, users in edges.items() for u in users)
    assert len(cover_left) + len(right) == len(matching)
    return matching, sorted(cover_left), sorted(right)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root', type=Path, required=True)
    ap.add_argument('--graphs', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    if not __debug__ or args.out.exists():
        ap.error('Assertions must be enabled and --out must be new')
    package = args.package_root.resolve()
    args.graphs, args.out = args.graphs.resolve(), args.out.resolve()
    if args.out == package or package in args.out.parents:
        ap.error('--out must be outside the reproduction package')
    sys.path.insert(0, str(package / 'science/code'))
    from object_evaluator import Graph as ObjectGraph
    pins = json.loads((package / 'science/INPUT_GRAPHS.json').read_text(encoding='utf-8'))['graphs']
    old_path = package / 'observed_run/canonical/runtime/CANONICAL_QUOTA_CONSTRUCTION.json'
    old_bytes = old_path.read_bytes()
    prior = {r['graph']: r for r in json.loads(old_bytes)['rows']}
    envelope_path = package / 'science/reference/independent_typed/per_account_envelopes.csv'
    retained_envelopes = {}
    with envelope_path.open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            if r['model'] == 'R':
                masks = [sum(CSV_BITS[x] for x in r[k].split('|') if x) for k in ('anchor', 'fixed', 'possible')]
                retained_envelopes[(r['graph'], int(r['node']))] = masks
    args.out.mkdir(parents=True)
    start = time.perf_counter()
    counts = Counter()
    totals = {k: Counter() for k in ('anchor', 'retained_808', 'modified', 'commit_only')}
    records, edge_records = [], []
    all_addresses = set()
    for pin in sorted(pins, key=lambda r: r['relative_path']):
        name = Path(pin['relative_path']).name
        raw = (args.graphs / name).read_bytes()
        assert len(raw) == pin['bytes'] and digest(raw) == pin['sha256']
        text = raw.decode('utf-8')
        g, second = Graph(text), ObjectGraph(DecodedInput(text))
        def replay(a):
            ours = g.evaluate(a)
            theirs = second.eval('R', a)
            assert ours == {u: sum(ROLE_BITS[r] for r in roles) for u, roles in theirs.items()}
            return ours
        anchor_assignment = dict.fromkeys(g.missing, -1)
        anchor = replay(anchor_assignment)
        lower, upper = g.envelopes()
        for u in g.population:
            assert [anchor[u], lower[u], upper[u]] == retained_envelopes[(name, u)]
            assert lower[u] & ~anchor[u] == 0 and anchor[u] & ~upper[u] == 0
        candidates = [u for u in g.population if anchor[u] == A and lower[u] & ~B == 0 and B & ~upper[u] == 0]
        edges = defaultdict(list)
        for obj in g.missing:
            for u in candidates:
                if g.actor(u, {obj: u}, [obj]) == B:
                    edges[obj].append(u)
                    edge_records.append({'graph': name, 'object': obj, 'recipient': u, 'object_type': g.kind[obj],
                                         'object_address': g.address[obj], 'recipient_address': g.address[u]})
        matched, cl, cr = matching_and_cover(edges)
        original = {int(o): u for o, u in prior[name]['complete_assignment'].items()}
        original_roles = replay(original)
        assert Counter(original_roles.values()) == Counter({int(k): v for k, v in prior[name]['final_histogram'].items()})
        a = dict(original)
        recipients = set(matched.values())
        for obj in a:
            if a[obj] in recipients:
                a[obj] = -1
        a.update(matched)
        modified_roles = replay(a)
        commits = [o for o in g.missing if g.kind[o] == 'COMMIT']
        accts = [u for u in g.population if anchor[u] == A]
        commit_assignment = dict(anchor_assignment)
        commit_assignment.update(dict(zip(commits, accts)))
        commit_roles = replay(commit_assignment)
        commit_gain = min(len(commits), len(accts))
        assert sum(score(x) for x in commit_roles.values()) - sum(score(x) for x in anchor.values()) == commit_gain
        assert Counter(commit_roles.values())[B] == Counter(anchor.values())[B]
        got = defaultdict(list)
        for obj, u in a.items():
            if u != -1:
                got[u].append(obj)
        assert all(len(v) == 1 for v in got.values())
        removable = [o for o, u in a.items() if u != -1 and u not in recipients
                     and score(modified_roles[u]) - score(anchor[u]) == 1]
        for label, profiles in (('anchor', anchor), ('retained_808', original_roles), ('modified', modified_roles), ('commit_only', commit_roles)):
            totals[label].update(profiles.values())
        for obj in g.missing:
            address = json.dumps(g.address[obj])
            assert address not in all_addresses
            all_addresses.add(address)
        counts.update(graphs=1, accounts=len(g.population), missing=len(g.missing), missing_commits=len(commits), envelope_candidates=len(candidates), double_gain_edges=sum(map(len,edges.values())), double_gain_matching=len(matched), commit_gain=commit_gain)
        records.append({'graph': name, 'sha256': pin['sha256'], 'anchor_histogram': dict(Counter(anchor.values())),
                        'double_gain_matching': matched, 'double_gain_vertex_cover_objects': cl, 'double_gain_vertex_cover_accounts': cr,
                        'modified_assignment': a, 'removable_unit_gains': removable,
                        'commit_only_assignment': commit_assignment, 'commit_only_histogram': dict(Counter(commit_roles.values())),
                        'commit_only_exact_gain': commit_gain})
    assert counts['graphs'] == 100 and counts['missing'] == 3037 and counts['accounts'] == 28368
    anchor_difference = totals['anchor'][B] - totals['anchor'][A]
    modified_difference = totals['modified'][B] - totals['modified'][A]
    matched_total = counts['double_gain_matching']
    to_trim = modified_difference - 1
    assert to_trim >= 0
    remaining = to_trim
    for r in records:
        a = r['modified_assignment']
        for obj in r['removable_unit_gains']:
            if remaining == 0:
                break
            a[obj] = -1
            remaining -= 1
        r['minimum_strict_assignment'] = a
    assert remaining == 0
    final_hist, tie_hist = Counter(), Counter()
    strict_budget = tie_budget = 0
    tie_done = False
    for r in records:
        text = (args.graphs / r['graph']).read_text(encoding='utf-8')
        g, second = Graph(text), ObjectGraph(DecodedInput(text))
        a = r.pop('minimum_strict_assignment')
        roles = g.evaluate(a)
        assert roles == {u: sum(ROLE_BITS[x] for x in xs) for u, xs in second.eval('R', a).items()}
        final_hist.update(roles.values())
        strict_budget += sum(u != -1 for u in a.values())
        tie = dict(a)
        if not tie_done:
            for obj in r['removable_unit_gains']:
                if tie[obj] != -1:
                    tie[obj] = -1
                    tie_done = True
                    break
        tie_roles = g.evaluate(tie)
        assert tie_roles == {u: sum(ROLE_BITS[x] for x in xs) for u, xs in second.eval('R', tie).items()}
        tie_hist.update(tie_roles.values())
        tie_budget += sum(u != -1 for u in tie.values())
        r['minimum_strict_assignment'] = a
        r['minimum_strict_histogram'] = dict(Counter(roles.values()))
        r['minimum_tie_assignment'] = tie
        r.pop('modified_assignment')
        r.pop('removable_unit_gains')
    assert final_hist[B] - final_hist[A] == 1
    assert tie_hist[B] - tie_hist[A] == 0
    assert strict_budget == 1 - anchor_difference - matched_total
    assert tie_budget == -anchor_difference - matched_total
    ranked = sorted((k for k in final_hist if k), key=lambda k: (-final_hist[k], k))
    assert ranked[:6] == [32, 2, 16, 34, 48, 1]
    assert all(final_hist[ranked[i]] > final_hist[ranked[i+1]] for i in range(5))
    result = {'status': 'passed', 'model': 'R', 'A': A, 'B': B, 'counts': dict(counts),
              'anchor_difference_B_minus_A': anchor_difference,
              'double_gain_matching_size': matched_total,
              'universal_gain_bound': 'gain <= internal_object_budget + maximum_singleton_double_gain_matching_size',
              'minimum_strict_reversal_budget': strict_budget, 'minimum_tie_budget': tie_budget,
              'attained_strict_histogram': dict(final_hist), 'attained_tie_histogram': dict(tie_hist),
              'attained_top_six': [{'mask': k, 'count': final_hist[k]} for k in ranked[:6]],
              'commit_only_maximum_B_minus_A': totals['commit_only'][B] - totals['commit_only'][A],
              'commit_only_histogram': dict(totals['commit_only']),
              'seconds': time.perf_counter()-start,
              'source_sha256': digest(Path(__file__).read_bytes()),
              'input_manifest_sha256': digest((package/'science/INPUT_GRAPHS.json').read_bytes()),
              'retained_808_source_sha256': digest(old_bytes),
              'retained_object_evaluator_sha256': digest((package/'science/code/object_evaluator.py').read_bytes()),
              'scope': 'Fresh 100-graph raw replay for R and two stipulated author domains. Not a historical mechanism model or probability estimate.'}
    write(args.out/'RESULTS.json', result)
    write(args.out/'DOUBLE_GAIN_EDGES.json', edge_records)
    write(args.out/'COMPLETE_ASSIGNMENTS.json', {'graphs': records})
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
