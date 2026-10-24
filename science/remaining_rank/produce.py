#!/usr/bin/env python3
"""Portable raw-data producer for the R DEV-MER/all6 resource certificate.

Standard library only. Does not import original scientific code or read reports.
Every input is verified before use. All output is built outside the package.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations
from pathlib import Path
import argparse
import hashlib
import json
import os
import tempfile

PIN_SHA = '795d686373c1fe5738ad6261542d71722234ee122ecd493192dddd85ee45135b'
DIRECT = ('DEV', 'REP', 'MER', 'REV')
RESOURCES = DIRECT + ('COM',)
BITS = {'DEV': 1, 'REP': 2, 'MER': 4, 'REV': 8, 'COM': 16, 'CHE': 32}
ALL = frozenset(BITS)
NEG = frozenset({'DEV', 'MER'})
OBJECT = {'ISSUE', 'PULL', 'REVIEW', 'COMMIT', 'COMMENT'}
PARENT = {'ISSUE', 'PULL', 'REVIEW'}
EXTERNAL = -1


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mask(roles):
    return sum(BITS[r] for r in roles)


def histogram(profiles):
    counts = Counter(mask(q) for q in profiles.values())
    return {str(k): counts[k] for k in sorted(counts)}


def score(hist):
    return hist.get('63', 0) - hist.get('5', 0)


def inside(path, root):
    return path == root or root in path.parents


def checked_inputs(root):
    pinpath = root / 'EXPECTED_SCIENTIFIC_INPUTS.json'
    assert sha(pinpath) == PIN_SHA, 'Input manifest identity mismatch'
    pins = json.loads(pinpath.read_text(encoding='utf-8'))['files']
    assert len(pins) == 103, 'Expected exactly 103 scientific input pins'
    for rel, pin in sorted(pins.items()):
        rp = Path(rel)
        assert not rp.is_absolute() and '..' not in rp.parts, 'Unsafe pinned path'
        path = (root / rp).resolve()
        assert inside(path, root) and path.is_file(), 'Missing/outside pinned input'
        assert path.stat().st_size == pin['bytes'] and sha(path) == pin['sha256'], 'Input hash mismatch: ' + rel
    graphs = [(rel, pin) for rel, pin in sorted(pins.items())
              if rel.startswith('science/inputs/graphs/') and rel.endswith('.json')]
    assert len(graphs) == 100
    return graphs


def parse_graph(path, pin):
    blob = path.read_bytes()
    assert len(blob) == pin['bytes'] and hashlib.sha256(blob).hexdigest() == pin['sha256']
    body = json.loads(blob)[1]['graphJSON'][1]
    addresses = body['sortedNodeAddresses']
    present = {n['index'] for n in body['nodes']}
    users = {i for i in present if addresses[i][:3] == ['sourcecred', 'github', 'USERLIKE']
             and addresses[i][3] in {'USER', 'BOT'}}
    kinds = {i: addresses[i][2] for i in present
             if addresses[i][:2] == ['sourcecred', 'github'] and addresses[i][2] in OBJECT}
    known, parents, reacts = defaultdict(set), defaultdict(set), defaultdict(set)
    author_targets, merged = set(), set()
    for edge in body['edges']:
        src, dst, kind = edge['srcIndex'], edge['dstIndex'], edge['address'][2]
        if kind == 'AUTHORS' and dst in kinds:
            author_targets.add(dst)
            assert src in users, 'Author source outside fixed USER/BOT domain'
            known[dst].add(src)
        if src not in present or dst not in present:
            continue
        if kind == 'HAS_PARENT' and kinds.get(src) == 'COMMENT' and kinds.get(dst) in PARENT:
            parents[src].add(dst)
        if kind == 'MERGED_AS' and kinds.get(src) == 'PULL' and kinds.get(dst) == 'COMMIT':
            merged.add(dst)
        if kind == 'REACTS' and src in users and kinds.get(dst) in PARENT | {'COMMENT'}:
            reacts[src].add(dst)
    assert all(len(known[o]) == 1 for o in author_targets)
    assert all(len(ps) <= 1 for ps in parents.values())
    parents = {c: next(iter(ps)) for c, ps in parents.items() if ps}
    missing = set(kinds) - author_targets
    comments = {o for o in missing if kinds[o] == 'COMMENT'}
    assert comments <= parents.keys(), 'Missing Comment without qualifying parent'
    direct = {o: {'ISSUE': 'REP', 'PULL': 'DEV', 'REVIEW': 'REV',
                  'COMMIT': 'MER' if o in merged else 'DEV'}.get(k) for o, k in kinds.items()}
    pools = {r: {o for o in missing if (direct[o] or 'COM') == r} for r in RESOURCES}
    graph = dict(users=users, kinds=kinds, known=known, parents=parents, reacts=reacts,
                 missing=missing, comments=comments, direct=direct, pools=pools)
    anchor = full_replay(graph, {})
    fixed_che, missing_che, fixed_com, missing_com = {}, {}, {}, {}
    owned = defaultdict(set)
    for o, people in known.items():
        for u in people:
            owned[u].add(o)
    for u in users:
        fixed_che[u] = {o for o in reacts[u] if o not in missing and u not in known[o]}
        missing_che[u] = reacts[u] & missing
        fixed_com[u], missing_com[u] = set(), set()
        for c in owned[u]:
            if kinds[c] != 'COMMENT' or c not in parents:
                continue
            p = parents[c]
            if p in missing:
                missing_com[u].add(p)
            elif u not in known[p]:
                fixed_com[u].add(c)
    graph.update(anchor=anchor, fixed_che=fixed_che, missing_che=missing_che,
                 fixed_com=fixed_com, missing_com=missing_com)
    return graph


def full_replay(graph, internal):
    """Evaluate the actual shared-author assignment, not a union of role ceilings."""
    authors = {o: {internal.get(o, EXTERNAL)} if o in graph['missing'] else graph['known'][o]
               for o in graph['kinds']}
    result = {u: set() for u in graph['users']}
    for o, people in authors.items():
        for u in people & graph['users']:
            role = graph['direct'][o]
            if role:
                result[u].add(role)
            elif o in graph['parents']:
                p = graph['parents'][o]
                result[u].add(graph['direct'][p] if u in authors[p] else 'COM')
    for u in graph['users']:
        if any(u not in authors[o] for o in graph['reacts'].get(u, set())):
            result[u].add('CHE')
    return result


def local_roles(graph, u, received):
    result = set(graph['anchor'][u]) & set(DIRECT)
    result.update(graph['direct'][o] for o in received if graph['direct'][o])
    if (graph['fixed_com'][u] or not graph['missing_com'][u] <= received
        or any(c in graph['parents'] and u not in graph['known'][graph['parents'][c]]
               and graph['parents'][c] not in received for c in received if graph['kinds'][c] == 'COMMENT')):
        result.add('COM')
    if graph['fixed_che'][u] or not graph['missing_che'][u] <= received:
        result.add('CHE')
    return result


def descriptors(graph):
    departures, entries = [], []
    for u, roles in sorted(graph['anchor'].items()):
        if roles == NEG:
            suitable = graph['pools']['REP'] | graph['pools']['REV']
            suitable |= {c for c in graph['comments'] if u not in graph['known'][graph['parents'][c]]
                         or graph['direct'][graph['parents'][c]] not in NEG}
            departures.append({'account': u, 'objects': sorted(suitable)})
        if 'CHE' not in roles or roles == ALL:
            continue
        demand = set(DIRECT) - roles
        if any(not graph['pools'][r] for r in demand):
            continue
        if 'COM' not in roles:
            if not any(u not in graph['known'][graph['parents'][c]] for c in graph['comments']):
                continue
            demand.add('COM')
        entries.append({'account': u, 'anchor_mask': mask(roles), 'demand': sorted(demand)})
    return departures, entries


def subset_bounds(graph, departures, entries):
    bounds, details = [], []
    for size in range(1, 6):
        for labels in combinations(RESOURCES, size):
            labels = set(labels)
            objects = set().union(*(graph['pools'][r] for r in labels))
            charged, free = set(), set()
            for row in departures:
                if not row['objects']:
                    continue
                (charged if set(row['objects']) <= objects else free).add(row['account'])
            for row in entries:
                (charged if set(row['demand']) & labels else free).add(row['account'])
            assert not charged & free
            bound = {'types': sorted(labels), 'resource_count': len(objects),
                     'charged_count': len(charged), 'free_count': len(free),
                     'gain_upper': len(free) + min(len(charged), len(objects))}
            bounds.append(bound)
            details.append((sorted(objects), sorted(charged), sorted(free)))
    selected = min(range(31), key=lambda i: bounds[i]['gain_upper'])
    return bounds, selected, details[selected]


def singleton_edges(graph, departures, entries):
    edges = set()
    for row in departures:
        for o in row['objects']:
            q = local_roles(graph, row['account'], {o})
            assert q != NEG and q != ALL
            edges.add((o, row['account']))
    for row in entries:
        if len(row['demand']) != 1:
            continue
        for o in graph['pools'][row['demand'][0]]:
            if local_roles(graph, row['account'], {o}) == ALL:
                edges.add((o, row['account']))
    return sorted(edges)


def matching_and_cover(edges):
    adj = defaultdict(list)
    for obj, user in edges:
        adj[obj].append(user)
    left, right = {}, {}
    for start in sorted(adj):
        queue = deque([start])
        seen_left, previous = {start}, {}
        free_user = None
        while queue and free_user is None:
            obj = queue.popleft()
            for user in adj[obj]:
                if user in previous:
                    continue
                previous[user] = obj
                if user not in right:
                    free_user = user
                    break
                nxt = right[user]
                if nxt not in seen_left:
                    seen_left.add(nxt)
                    queue.append(nxt)
        if free_user is not None:
            user = free_user
            while True:
                obj = previous[user]
                old = left.get(obj)
                left[obj], right[user] = user, obj
                if old is None:
                    break
                user = old
    reached_l, reached_r = set(adj) - set(left), set()
    queue = deque(sorted(reached_l))
    while queue:
        obj = queue.popleft()
        for user in adj[obj]:
            if left.get(obj) == user or user in reached_r:
                continue
            reached_r.add(user)
            if user in right and right[user] not in reached_l:
                reached_l.add(right[user])
                queue.append(right[user])
    cover_l = set(adj) - reached_l
    assert all(o in cover_l or u in reached_r for o, u in edges)
    assert len(cover_l) + len(reached_r) == len(left)
    return left, {'objects': sorted(cover_l), 'accounts': sorted(reached_r)}


def process(root, rel, pin):
    graph = parse_graph(root / rel, pin)
    dep, ent = descriptors(graph)
    bounds, chosen, details = subset_bounds(graph, dep, ent)
    edges = singleton_edges(graph, dep, ent)
    matching, cover = matching_and_cover(edges)
    after = full_replay(graph, matching)
    anchor_hist, after_hist = histogram(graph['anchor']), histogram(after)
    assert score(after_hist) - score(anchor_hist) == len(matching)
    recipients = set(matching.values())
    assert len(recipients) == len(matching)
    for u in graph['users']:
        if u not in recipients:
            assert after[u] == graph['anchor'][u]
    return {'input_path': rel, 'input_sha256': pin['sha256'], 'input_bytes': pin['bytes'],
            'accounts': len(graph['users']), 'missing': len(graph['missing']),
            'anchor_histogram': anchor_hist, 'anchor_F': score(anchor_hist),
            'resource_pools': {r: sorted(graph['pools'][r]) for r in RESOURCES},
            'departures': dep, 'all6_necessary': ent, 'subset_bounds': bounds,
            'selected_bound_index': chosen, 'selected_resource_objects': details[0],
            'selected_charged_accounts': details[1], 'selected_free_accounts': details[2],
            'singleton_edges': [list(e) for e in edges],
            'matching': [[o, matching[o]] for o in sorted(matching)], 'vertex_cover': cover,
            'complete_assignment': [[o, matching.get(o)] for o in sorted(graph['missing'])],
            'attained_histogram': after_hist, 'attained_F': score(after_hist),
            'internal_assignments': len(matching)}


def summary(rows, certificate_sha, producer_sha):
    total = Counter()
    for row in rows:
        b = row['subset_bounds'][row['selected_bound_index']]
        total.update({'accounts': row['accounts'], 'missing': row['missing'],
                      'anchor_DEV_MER': row['anchor_histogram'].get('5', 0),
                      'anchor_all6': row['anchor_histogram'].get('63', 0), 'anchor_F': row['anchor_F'],
                      'departure_candidates': sum(bool(e['objects']) for e in row['departures']),
                      'all6_necessary_candidates': len(row['all6_necessary']),
                      'singleton_edges': len(row['singleton_edges']), 'matching_gain': len(row['matching']),
                      'selected_free_allowance': b['free_count'],
                      'selected_effective_charged_allowance': min(b['charged_count'], b['resource_count']),
                      'positive_gain_upper': b['gain_upper'],
                      'attained_DEV_MER': row['attained_histogram'].get('5', 0),
                      'attained_all6': row['attained_histogram'].get('63', 0), 'attained_F': row['attained_F']})
    upper = total['anchor_F'] + total['positive_gain_upper']
    assert total['attained_F'] <= upper
    return {'schema_version': 1, 'model': 'R', 'status': 'passed', 'target': {'A': 5, 'B': 63},
            'graphs': len(rows), 'pinned_inputs_checked': 103, **dict(total),
            'full_domain_F_upper': upper,
            'maximum_bracket': {'lower_attained': total['attained_F'], 'upper_safe': upper},
            'sharpness_claimed': False, 'exact_attainable_interval_claimed': False,
            'minimum_budget_claimed': False,
            'current_status': 'strict_order_certified' if upper < 0 else 'unresolved',
            'certificate_sha256': certificate_sha, 'producer_sha256': producer_sha,
            'input_manifest_sha256': PIN_SHA}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    if not __debug__:
        ap.error('Do not disable assertions (-O/PYTHONOPTIMIZE)')
    root, out = args.package_root.resolve(), args.out.resolve()
    assert root.is_dir() and not inside(out, root), 'Output must be outside the input package'
    assert not out.exists(), 'Output already exists; never overwrite'
    graphs = checked_inputs(root)
    rows = [process(root, rel, pin) for rel, pin in graphs]
    producer_sha = sha(Path(__file__))
    cert = {'schema_version': 1, 'model': 'R',
            'target': {'A': 5, 'B': 63, 'contribution': 'H_all6-H_DEV_MER'},
            'input_manifest_sha256': PIN_SHA, 'input_count': 103,
            'producer_sha256': producer_sha, 'graphs': rows}
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='remaining-rank-', dir=out.parent) as temp:
        temp = Path(temp)
        cp = temp / 'CERTIFICATE.json'
        cp.write_text(json.dumps(cert, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        result = summary(rows, sha(cp), producer_sha)
        (temp / 'SUMMARY.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        # Recheck all pinned bytes after computation, before installing success.
        checked_inputs(root)
        assert not out.exists(), 'Output appeared during execution'
        os.rename(temp, out)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
