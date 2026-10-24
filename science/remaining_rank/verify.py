#!/usr/bin/env python3
"""Independent, self-contained standard-library R remaining-rank verifier.

The parser, Table-1 full role evaluator, candidate conditions, and singleton
witness-count checker are independent of producer.py. No study reports,
installed numerical packages, solver, or producer import is used.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import itertools
import json
import sys

PIN_SHA256 = '795d686373c1fe5738ad6261542d71722234ee122ecd493192dddd85ee45135b'
RESOURCE = ('DEV', 'REP', 'MER', 'REV', 'COM')
ROLE_ORDER = RESOURCE + ('CHE',)
ROLE_BIT = {r: 1 << i for i, r in enumerate(ROLE_ORDER)}
DIRECT = frozenset(RESOURCE[:4])
NEG = frozenset(('DEV', 'MER'))
ALL = frozenset(ROLE_ORDER)
QUAL = frozenset(('ISSUE', 'PULL', 'REVIEW'))
REACT = QUAL | {'COMMENT'}
TYPES = REACT | {'COMMIT'}
EXTERNAL = -1


class VerificationFailure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise VerificationFailure(message)


def strict_equal(actual, expected, label):
    """JSON comparison preserves types (unlike Python's True == 1)."""
    require(json.dumps(actual, sort_keys=True, separators=(',', ':')) ==
            json.dumps(expected, sort_keys=True, separators=(',', ':')), label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def no_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'duplicate JSON key: ' + key)
        out[key] = value
    return out


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=no_duplicate_keys)


def inside(child, parent):
    return child == parent or parent in child.parents


def safe_input(package, relative):
    p = PurePosixPath(relative)
    require(not p.is_absolute() and '..' not in p.parts and str(p) == relative,
            'unsafe input path: ' + relative)
    target = (package / relative).resolve()
    require(inside(target, package) and target.is_file(), 'input missing/outside package: ' + relative)
    return target


def validate_pins(package):
    pinpath = package / 'EXPECTED_SCIENTIFIC_INPUTS.json'
    require(pinpath.is_file() and sha(pinpath) == PIN_SHA256, 'input manifest SHA256 mismatch')
    manifest = read_json(pinpath)
    require(set(manifest) == {'files'}, 'unexpected input manifest fields')
    pins = manifest['files']
    require(type(pins) is dict and len(pins) == 103, 'expected exactly 103 pinned inputs')
    for relative, pin in sorted(pins.items()):
        target = safe_input(package, relative)
        require(target.stat().st_size == pin['bytes'] and sha(target) == pin['sha256'],
                'input hash/length mismatch: ' + relative)
    graph_paths = sorted(p for p in pins if p.startswith('science/inputs/graphs/') and p.endswith('.json'))
    require(len(graph_paths) == 100, 'expected exactly 100 pinned graphs')
    return pins, graph_paths


@dataclass
class Graph:
    users: tuple
    # Object value: (type, recorded author or None when missing, merged flag).
    objects: dict
    parents: dict
    reactions: tuple

    def missing(self):
        return tuple(sorted(o for o, (_, a, _) in self.objects.items() if a is None))


def raw_graph(path, pin):
    blob = path.read_bytes()
    require(len(blob) == pin['bytes'] and hashlib.sha256(blob).hexdigest() == pin['sha256'],
            'graph bytes changed after pin validation: ' + path.name)
    data = json.loads(blob, object_pairs_hook=no_duplicate_keys)[1]['graphJSON'][1]
    addresses = data['sortedNodeAddresses']
    present = {n['index'] for n in data['nodes']}
    users = {i for i in present if addresses[i][:3] == ['sourcecred', 'github', 'USERLIKE']
             and addresses[i][3] in {'USER', 'BOT'}}
    objects = {i: [addresses[i][2], None, False] for i in present
               if addresses[i][:2] == ['sourcecred', 'github'] and addresses[i][2] in TYPES}
    relations = defaultdict(list)
    for e in data['edges']:
        relations[e['address'][2]].append((e['srcIndex'], e['dstIndex']))
    incoming = defaultdict(set)
    for source, target in relations['AUTHORS']:
        if target in objects:
            incoming[target].add(source)
    for obj, authors in incoming.items():
        valid = authors & users
        require(len(valid) == 1 and not (authors - users),
                'unsupported nonunique/dangling known author: ' + path.name)
        objects[obj][1] = next(iter(valid))
    parent_sets = defaultdict(set)
    for source, target in relations['HAS_PARENT']:
        if source in objects and target in objects and objects[source][0] == 'COMMENT' and objects[target][0] in QUAL:
            parent_sets[source].add(target)
    require(all(len(ps) == 1 for ps in parent_sets.values()), 'unsupported multi-parent comment')
    for source, target in relations['MERGED_AS']:
        if source in objects and target in objects and objects[source][0] == 'PULL' and objects[target][0] == 'COMMIT':
            objects[target][2] = True
    reactions = {(u, o) for u, o in relations['REACTS']
                 if u in users and o in objects and objects[o][0] in REACT}
    g = Graph(tuple(sorted(users)), {o: tuple(v) for o, v in objects.items()},
              {c: next(iter(ps)) for c, ps in parent_sets.items()}, tuple(sorted(reactions)))
    require(all(g.objects[o][0] != 'COMMENT' or o in g.parents for o in g.missing()),
            'unsupported parentless missing comment')
    return g


def direct(g, obj):
    kind, _, merged = g.objects[obj]
    return {'ISSUE': 'REP', 'PULL': 'DEV', 'REVIEW': 'REV',
            'COMMIT': 'MER' if merged else 'DEV'}.get(kind)


def full_roles(g, assignment):
    """Literal object-centric full R replay, not the local state compiler."""
    authors = {o: assignment.get(o, EXTERNAL) if a is None else a
               for o, (_, a, _) in g.objects.items()}
    result = {u: set() for u in g.users}
    for obj, (kind, _, merged) in g.objects.items():
        u = authors[obj]
        if u not in result:
            continue
        if kind == 'ISSUE':
            result[u].add('REP')
        elif kind == 'PULL':
            result[u].add('DEV')
        elif kind == 'REVIEW':
            result[u].add('REV')
        elif kind == 'COMMIT':
            result[u].add('MER' if merged else 'DEV')
        elif kind == 'COMMENT' and obj in g.parents:
            parent = g.parents[obj]
            if authors[parent] == u:
                result[u].add({'ISSUE': 'REP', 'PULL': 'DEV', 'REVIEW': 'REV'}[g.objects[parent][0]])
            else:
                result[u].add('COM')
    for u, target in g.reactions:
        if authors[target] != u:
            result[u].add('CHE')
    return {u: frozenset(q) for u, q in result.items()}


def mask(q):
    return sum(ROLE_BIT[r] for r in q)


def histogram(profiles):
    return {str(k): v for k, v in sorted(Counter(mask(q) for q in profiles.values()).items())}


def score(q):
    return int(q == ALL) - int(q == NEG)


def candidates(g, anchor):
    missing = set(g.missing())
    classes = {o: direct(g, o) or 'COM' for o in missing}
    pools = {r: {o for o in missing if classes[o] == r} for r in RESOURCE}
    departures = {}
    entries = {}
    for u, q in anchor.items():
        if q == NEG:
            choices = set()
            for o in missing:
                r = direct(g, o)
                if r and r not in q:
                    choices.add(o)
                elif r is None:
                    p = g.parents.get(o)
                    if p is not None:
                        route = direct(g, p) if g.objects[p][1] == u else 'COM'
                        if route not in q:
                            choices.add(o)
            departures[u] = choices
        if 'CHE' not in q or q == ALL:
            continue
        missing_direct = DIRECT - q
        if any(not pools[r] for r in missing_direct):
            continue
        productive = {c for c in pools['COM'] if c in g.parents and g.objects[g.parents[c]][1] != u}
        if 'COM' not in q and not productive:
            continue
        required = missing_direct | ({'COM'} if 'COM' not in q else set())
        require(bool(required), 'entry with no missing target role')
        entries[u] = {'required': required, 'missing_direct': missing_direct,
                      'needs_comment': 'COM' not in q, 'anchor_mask': mask(q)}
    require(not (departures.keys() & entries.keys()), 'positive event classes overlap')
    return classes, pools, departures, entries


def all_capacities(classes, departures, entries):
    departures = {u: alternatives for u, alternatives in departures.items() if alternatives}
    capacities = []
    for size in range(1, len(RESOURCE) + 1):
        for labels in itertools.combinations(RESOURCE, size):
            types = set(labels)
            resources = {o for o, r in classes.items() if r in types}
            charged = {u for u, alternatives in departures.items() if alternatives <= resources}
            charged |= {u for u, event in entries.items() if event['required'] & types}
            free = (departures.keys() | entries.keys()) - charged
            capacities.append({'types': sorted(labels), 'resource_count': len(resources),
                               'charged_count': len(charged), 'free_count': len(free),
                               'gain_upper': len(free) + min(len(resources), len(charged)),
                               '_resources': resources, '_charged': charged, '_free': free})
    return capacities


def singleton_edges(g, anchor):
    """Check every object/account singleton by updates to exact witness counts.

    This intentionally does not use the candidate necessary-condition compiler.
    A known comment can switch COM -> own-parent role when its missing parent
    goes to the account. Its witness must be removed as well as the new one added.
    """
    counts = {u: Counter() for u in g.users}
    child_counts = defaultdict(Counter)
    missing_reactions = defaultdict(set)
    for obj, (kind, author, merged) in g.objects.items():
        if author is None:
            continue
        route = direct(g, obj)
        if route:
            counts[author][route] += 1
        elif obj in g.parents:
            parent = g.parents[obj]
            route = direct(g, parent) if g.objects[parent][1] == author else 'COM'
            counts[author][route] += 1
            if g.objects[parent][1] is None:
                child_counts[parent][author] += 1
    for u, target in g.reactions:
        if g.objects[target][1] != u:
            counts[u]['CHE'] += 1
            if g.objects[target][1] is None:
                missing_reactions[u].add(target)
    for u in g.users:
        require(frozenset(r for r, n in counts[u].items() if n) == anchor[u], 'anchor witness count mismatch')
    edges = []
    checks = 0
    for obj in g.missing():
        dr = direct(g, obj)
        for u in g.users:
            c = counts[u].copy()
            if dr:
                c[dr] += 1
            elif obj in g.parents:
                parent = g.parents[obj]
                c[direct(g, parent) if g.objects[parent][1] == u else 'COM'] += 1
            switched = child_counts.get(obj, {}).get(u, 0)
            if switched:
                c['COM'] -= switched
                c[direct(g, obj)] += switched
            if obj in missing_reactions[u]:
                c['CHE'] -= 1
            require(all(n >= 0 for n in c.values()), 'negative witness count')
            after = frozenset(r for r, n in c.items() if n)
            delta = score(after) - score(anchor[u])
            require(delta <= 1, 'unexpected positive gain greater than one')
            if delta > 0:
                edges.append([obj, u])
            checks += 1
    return edges, checks


def pair_map(value, label, nullable=False):
    require(type(value) is list, label + ': expected list')
    result = {}
    for pair in value:
        require(type(pair) is list and len(pair) == 2 and type(pair[0]) is int,
                label + ': malformed pair')
        require(type(pair[1]) is int or (nullable and pair[1] is None), label + ': malformed author')
        require(pair[0] not in result, label + ': duplicate object')
        result[pair[0]] = pair[1]
    return result


# The schema-specific main checker is appended once SCHEMA.md is frozen.


def sorted_ids(value, label, allowed):
    require(type(value) is list and all(type(x) is int for x in value), label + ': expected integer list')
    require(value == sorted(set(value)) and set(value) <= set(allowed), label + ': invalid/duplicate/unsorted IDs')
    return set(value)


def verify_graph(g, pin, relative, row):
    expected_keys = {
        'input_path', 'input_sha256', 'input_bytes', 'accounts', 'missing',
        'anchor_histogram', 'anchor_F', 'resource_pools', 'departures', 'all6_necessary',
        'subset_bounds', 'selected_bound_index', 'selected_resource_objects',
        'selected_charged_accounts', 'selected_free_accounts', 'singleton_edges',
        'matching', 'vertex_cover', 'complete_assignment', 'attained_histogram',
        'attained_F', 'internal_assignments'}
    require(type(row) is dict and set(row) == expected_keys, 'unexpected graph record fields: ' + relative)
    strict_equal(row['input_path'], relative, 'graph order/path mismatch')
    strict_equal(row['input_sha256'], pin['sha256'], 'graph hash mismatch in certificate')
    strict_equal(row['input_bytes'], pin['bytes'], 'graph length mismatch in certificate')
    strict_equal(row['accounts'], len(g.users), 'account count mismatch')
    strict_equal(row['missing'], len(g.missing()), 'missing count mismatch')
    anchor = full_roles(g, {})
    anchor_hist = histogram(anchor)
    anchor_F = sum(score(q) for q in anchor.values())
    strict_equal(row['anchor_histogram'], anchor_hist, 'anchor histogram mismatch')
    strict_equal(row['anchor_F'], anchor_F, 'anchor F mismatch')
    classes, pools, departures, entries = candidates(g, anchor)
    strict_equal(row['resource_pools'], {r: sorted(pools[r]) for r in RESOURCE}, 'resource pools mismatch')
    strict_equal(row['departures'], [{'account': u, 'objects': sorted(alternatives)}
                                    for u, alternatives in sorted(departures.items())], 'departure candidates mismatch')
    strict_equal(row['all6_necessary'], [{'account': u, 'anchor_mask': event['anchor_mask'],
                                         'demand': sorted(event['required'])}
                                        for u, event in sorted(entries.items())], 'all6 necessary candidates mismatch')
    caps = all_capacities(classes, departures, entries)
    serial_caps = [{k: v for k, v in c.items() if not k.startswith('_')} for c in caps]
    strict_equal(row['subset_bounds'], serial_caps, '31 resource subset bounds mismatch')
    selected_index = min(range(len(caps)), key=lambda i: caps[i]['gain_upper'])
    strict_equal(row['selected_bound_index'], selected_index, 'selected capacity bound is not first minimum')
    selected = caps[selected_index]
    strict_equal(row['selected_resource_objects'], sorted(selected['_resources']), 'selected resource list mismatch')
    strict_equal(row['selected_charged_accounts'], sorted(selected['_charged']), 'selected charged accounts mismatch')
    strict_equal(row['selected_free_accounts'], sorted(selected['_free']), 'selected free accounts mismatch')
    edges, singleton_checks = singleton_edges(g, anchor)
    strict_equal(row['singleton_edges'], edges, 'complete positive singleton edge set mismatch')
    edge_set = {tuple(pair) for pair in edges}
    matching = pair_map(row['matching'], 'matching')
    strict_equal(row['matching'], [[o, u] for o, u in sorted(matching.items())], 'matching is not sorted')
    require(set(matching) <= set(g.missing()) and set(matching.values()) <= set(g.users), 'matching endpoint outside domain')
    require(len(matching) == len(set(matching.values())), 'matching reuses an account')
    require(all((o, u) in edge_set for o, u in matching.items()), 'matching uses a nonpositive singleton')
    cover = row['vertex_cover']
    require(type(cover) is dict and set(cover) == {'objects', 'accounts'}, 'malformed vertex cover')
    left = sorted_ids(cover['objects'], 'object vertex cover', g.missing())
    right = sorted_ids(cover['accounts'], 'account vertex cover', g.users)
    require(all(o in left or u in right for o, u in edge_set), 'vertex cover misses a positive singleton edge')
    require(len(left) + len(right) == len(matching), 'matching and cover cardinalities differ')
    assignments = pair_map(row['complete_assignment'], 'complete assignment', nullable=True)
    require(set(assignments) == set(g.missing()), 'complete assignment does not contain every missing object exactly once')
    require(all(u is None or u in g.users for u in assignments.values()), 'complete assignment recipient outside domain')
    strict_equal(row['complete_assignment'], [[o, assignments[o]] for o in sorted(assignments)], 'complete assignment is not sorted')
    internal = {o: u for o, u in assignments.items() if u is not None}
    require(internal == matching, 'complete assignment differs from matching')
    attained = full_roles(g, {o: EXTERNAL if u is None else u for o, u in assignments.items()})
    attained_hist = histogram(attained)
    attained_F = sum(score(q) for q in attained.values())
    strict_equal(row['attained_histogram'], attained_hist, 'full-replay attained histogram mismatch')
    strict_equal(row['attained_F'], attained_F, 'full-replay attained F mismatch')
    strict_equal(row['internal_assignments'], len(internal), 'internal assignment count mismatch')
    recipients = set(internal.values())
    for u in g.users:
        if u in recipients:
            require(score(attained[u]) - score(anchor[u]) == 1, 'recipient does not gain one in full replay')
        else:
            require(attained[u] == anchor[u], 'unselected account changed in full replay')
    require(attained_F == anchor_F + len(matching), 'whole-world matching gain mismatch')
    require(attained_F <= anchor_F + selected['gain_upper'], 'attained lower exceeds safe upper')
    return {
        'input_path': relative, 'accounts': len(g.users), 'missing': len(g.missing()),
        'anchor_DEV_MER': int(anchor_hist.get('5', 0)), 'anchor_all6': int(anchor_hist.get('63', 0)),
        'anchor_F': anchor_F, 'departure_candidates': sum(bool(s) for s in departures.values()),
        'all6_necessary_candidates': len(entries), 'singleton_edges': len(edges),
        'matching_gain': len(matching), 'selected_free_allowance': selected['free_count'],
        'selected_effective_charged_allowance': min(selected['resource_count'], selected['charged_count']),
        'positive_gain_upper': selected['gain_upper'], 'attained_DEV_MER': int(attained_hist.get('5', 0)),
        'attained_all6': int(attained_hist.get('63', 0)), 'attained_F': attained_F,
        'full_domain_F_upper': anchor_F + selected['gain_upper'],
        'singleton_pairs_checked': singleton_checks, 'resource_subsets_checked': len(caps),
        'complete_author_assignments_checked': len(assignments), 'matching_cover_cardinality': len(matching)}


def verify(package, certdir):
    pins, paths = validate_pins(package)
    certpath = certdir / 'CERTIFICATE.json'
    summarypath = certdir / 'SUMMARY.json'
    require(certpath.is_file() and summarypath.is_file(), 'certificate directory must contain CERTIFICATE.json and SUMMARY.json')
    cert = read_json(certpath)
    summary = read_json(summarypath)
    producer = package / 'science/remaining_rank/produce.py'
    require(producer.is_file(), 'package lacks science/remaining_rank/produce.py')
    producer_sha = sha(producer)
    top = {'schema_version': 1, 'model': 'R', 'target': {'A': 5, 'B': 63, 'contribution': 'H_all6-H_DEV_MER'},
           'input_manifest_sha256': PIN_SHA256, 'input_count': 103, 'producer_sha256': producer_sha}
    require(type(cert) is dict and set(cert) == set(top) | {'graphs'}, 'unexpected certificate top-level fields')
    strict_equal({k: cert[k] for k in top}, top, 'certificate metadata/producer identity mismatch')
    require(type(cert['graphs']) is list and len(cert['graphs']) == len(paths), 'certificate must contain all 100 graphs')
    rows = []
    for relative, saved in zip(paths, cert['graphs']):
        graph = raw_graph(safe_input(package, relative), pins[relative])
        rows.append(verify_graph(graph, pins[relative], relative, saved))
    total_keys = ('accounts', 'missing', 'anchor_DEV_MER', 'anchor_all6', 'anchor_F',
                  'departure_candidates', 'all6_necessary_candidates', 'singleton_edges', 'matching_gain',
                  'selected_free_allowance', 'selected_effective_charged_allowance', 'positive_gain_upper',
                  'attained_DEV_MER', 'attained_all6', 'attained_F', 'full_domain_F_upper')
    totals = {k: sum(row[k] for row in rows) for k in total_keys}
    expected_summary = {
        'schema_version': 1, 'model': 'R', 'status': 'passed', 'target': {'A': 5, 'B': 63},
        'graphs': len(rows), 'pinned_inputs_checked': len(pins), **totals,
        'maximum_bracket': {'lower_attained': totals['attained_F'], 'upper_safe': totals['full_domain_F_upper']},
        'sharpness_claimed': False, 'exact_attainable_interval_claimed': False, 'minimum_budget_claimed': False,
        'current_status': 'strict_order_certified' if totals['full_domain_F_upper'] < 0 else 'unresolved',
        'certificate_sha256': sha(certpath), 'producer_sha256': producer_sha, 'input_manifest_sha256': PIN_SHA256}
    strict_equal(summary, expected_summary, 'SUMMARY.json differs from independently recomputed values')
    # Verify all bytes a second time so the receipt also detects changes during replay.
    validate_pins(package)
    return {
        'status': 'passed', 'verifier_sha256': sha(Path(__file__).resolve()),
        'producer_imported': False, 'old_reports_used_as_oracle': False,
        'solver_used': False, 'summary': expected_summary,
        'checks': {'pinned_inputs_checked': len(pins), 'pinned_inputs_rechecked_after_replay': len(pins),
                   'graphs': len(rows), 'resource_subsets': sum(r['resource_subsets_checked'] for r in rows),
                   'singleton_object_account_pairs': sum(r['singleton_pairs_checked'] for r in rows),
                   'positive_singleton_edges': sum(r['singleton_edges'] for r in rows),
                   'matching_cover_cardinality': sum(r['matching_cover_cardinality'] for r in rows),
                   'complete_author_assignments': sum(r['complete_author_assignments_checked'] for r in rows)},
        'per_graph': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-root', type=Path, required=True)
    parser.add_argument('--cert-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    package = args.package_root.resolve()
    certdir = args.cert_dir.resolve()
    out = args.out.resolve()
    require(package.is_dir(), '--package-root is not a directory')
    require(certdir.is_dir(), '--cert-dir is not a directory')
    require(not out.exists(), '--out must not exist')
    require(not inside(out, package) and not inside(package, out), '--out must be outside the input package')
    require(not inside(out, certdir) and not inside(certdir, out), '--out must not overlap the certificate directory')
    result = verify(package, certdir)
    # No successful output directory exists before every check has passed.
    out.mkdir(parents=True, exist_ok=False)
    (out / 'VERIFICATION.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'per_graph'}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (VerificationFailure, OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        print('VERIFICATION FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(2)
