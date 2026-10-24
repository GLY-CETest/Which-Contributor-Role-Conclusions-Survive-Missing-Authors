#!/usr/bin/env python3
"""Portable T/P remaining-order necessary-resource producer, standard library only.

Always re-read the same 100 raw pinned graphs; evaluate both models and every one
of the 63 predeclared resource unions. No old report or original program is read.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
import argparse
import hashlib
import json
import os
import tempfile

PIN_SHA = '795d686373c1fe5738ad6261542d71722234ee122ecd493192dddd85ee45135b'
RESOURCES = ('DEV', 'REP', 'MER', 'REVIEW', 'ISSUE_COMMENT', 'PULL_COMMENT')
BITS = {'DEV': 1, 'REP': 2, 'MER': 4, 'REV': 8, 'COM': 16, 'CHE': 32}
ALL = frozenset(BITS)
NEG = frozenset({'DEV', 'MER'})
QUAL = {'ISSUE', 'PULL', 'REVIEW'}
OBJECT = QUAL | {'COMMIT', 'COMMENT'}
EXT = -1


@dataclass
class Graph:
    users: set
    bots: set
    # Each object is (kind, known author or None, is_merged).
    objects: dict
    parents: dict
    reactions: dict

    def missing(self):
        return {o for o, (_, author, _) in self.objects.items() if author is None}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def direct(g, o):
    kind, _, merged = g.objects[o]
    return {'ISSUE': 'REP', 'PULL': 'DEV', 'REVIEW': 'REV',
            'COMMIT': 'MER' if merged else 'DEV'}.get(kind)


def comment_route(model, parent_kind, own):
    if own:
        return {'ISSUE': 'REP', 'PULL': 'DEV', 'REVIEW': 'REV'}.get(parent_kind)
    return 'COM' if parent_kind == 'ISSUE' else 'REV' if model == 'P' and parent_kind == 'PULL' else None


def evaluate(g, model, assignment):
    assert model in ('T', 'P')
    authors = {o: assignment.get(o, EXT) if author is None else author
               for o, (_, author, _) in g.objects.items()}
    result = {u: set() for u in g.users}
    for o, (kind, _, merged) in g.objects.items():
        u = authors[o]
        if u not in result:
            continue
        r = direct(g, o)
        if r:
            result[u].add(r)
        elif o in g.parents:
            p = g.parents[o]
            r = comment_route(model, g.objects[p][0], authors[p] == u)
            if r:
                result[u].add(r)
    for u in g.users:
        if any(g.objects[t][0] in QUAL | {'COMMENT'} and authors[t] != u
               for t in g.reactions.get(u, set())):
            result[u].add('CHE')
    return result


def read_graph(path, pin):
    blob = path.read_bytes()
    assert len(blob) == pin['bytes'] and hashlib.sha256(blob).hexdigest() == pin['sha256']
    body = json.loads(blob)[1]['graphJSON'][1]
    addresses = body['sortedNodeAddresses']
    nodes = {x['index'] for x in body['nodes']}
    users, bots = set(), set()
    objects = {}
    for i in nodes:
        a = addresses[i]
        if a[:2] != ['sourcecred', 'github']:
            continue
        if a[2] in OBJECT:
            objects[i] = [a[2], None, False]
        elif a[2:4] == ['USERLIKE', 'USER']:
            users.add(i)
        elif a[2:4] == ['USERLIKE', 'BOT']:
            bots.add(i)
    authors, parents, reactions = defaultdict(set), defaultdict(set), defaultdict(set)
    for edge in body['edges']:
        s, t, tag = edge['srcIndex'], edge['dstIndex'], edge['address'][2]
        if tag == 'AUTHORS' and t in objects:
            assert s in users | bots, 'Known author outside present USER/BOT domain'
            authors[t].add(s)
        if s not in nodes or t not in nodes:
            continue
        if tag == 'HAS_PARENT' and s in objects and t in objects and objects[s][0] == 'COMMENT' and objects[t][0] in QUAL:
            parents[s].add(t)
        if tag == 'MERGED_AS' and s in objects and t in objects and objects[s][0] == 'PULL' and objects[t][0] == 'COMMIT':
            objects[t][2] = True
        if tag == 'REACTS' and s in users and t in objects and objects[t][0] in QUAL | {'COMMENT'}:
            reactions[s].add(t)
    assert all(len(a) == 1 for a in authors.values())
    assert all(len(p) == 1 for p in parents.values())
    for o, a in authors.items():
        objects[o][1] = next(iter(a))
    g = Graph(users, bots, {o: tuple(x) for o, x in objects.items()},
              {c: next(iter(p)) for c, p in parents.items()}, dict(reactions))
    assert all(g.objects[o][0] != 'COMMENT' or o in g.parents for o in g.missing())
    return g


def resource_pools(g):
    pools = {r: set() for r in RESOURCES}
    for o in g.missing():
        r = direct(g, o)
        if r:
            pools['REVIEW' if r == 'REV' else r].add(o)
        elif o in g.parents:
            kind = g.objects[g.parents[o]][0]
            if kind == 'ISSUE':
                pools['ISSUE_COMMENT'].add(o)
            elif kind == 'PULL':
                pools['PULL_COMMENT'].add(o)
    union = set().union(*pools.values())
    assert sum(map(len, pools.values())) == len(union), 'Resource classes must be disjoint'
    return pools


def candidates(g, model, anchor, pools):
    departures, entries = {}, {}
    missing = g.missing()
    resource_union = set().union(*pools.values())
    for u, q in sorted(anchor.items()):
        if q == NEG:
            alternatives = set()
            for o in missing:
                r = direct(g, o)
                if r is None and o in g.parents:
                    p = g.parents[o]
                    r = comment_route(model, g.objects[p][0], g.objects[p][1] == u)
                if r and r not in NEG:
                    alternatives.add(o)
            assert alternatives <= resource_union, 'Unaccounted departure singleton resource'
            departures[u] = alternatives
        if 'CHE' not in q or q == ALL:
            continue
        needs = {}
        for role in ('DEV', 'REP', 'MER'):
            if role not in q:
                needs[role] = set(pools[role])
        if 'COM' not in q:
            needs['COM'] = {c for c in pools['ISSUE_COMMENT'] if g.objects[g.parents[c]][1] != u}
        if 'REV' not in q:
            needs['REV'] = set(pools['REVIEW'])
            if model == 'P':
                needs['REV'] |= {c for c in pools['PULL_COMMENT'] if g.objects[g.parents[c]][1] != u}
        assert needs, 'Non-all6 CHE anchor must lack a required role'
        if all(needs.values()):
            entries[u] = needs
    return departures, entries


def all_bounds(pools, departures, entries):
    bounds, details = [], []
    for size in range(1, 7):
        for names in combinations(RESOURCES, size):
            union = set().union(*(pools[r] for r in names))
            charged, free = set(), set()
            for u, alternatives in departures.items():
                if alternatives:
                    (charged if alternatives <= union else free).add(u)
            for u, needs in entries.items():
                (charged if any(pool <= union for pool in needs.values()) else free).add(u)
            assert not charged & free
            bounds.append({'types': sorted(names), 'supply': len(union), 'charged': len(charged),
                           'free': len(free), 'positive_gain_upper': len(free) + min(len(charged), len(union))})
            details.append({'resource_objects': sorted(union), 'charged_accounts': sorted(charged),
                            'free_accounts': sorted(free)})
    assert len(bounds) == 63
    best = min(range(63), key=lambda i: bounds[i]['positive_gain_upper'])
    return bounds, best, details[best]


def mask(q):
    return sum(BITS[r] for r in q)


def encode(g, model, rel, pin):
    anchor = evaluate(g, model, {})
    pools = resource_pools(g)
    dep, ent = candidates(g, model, anchor, pools)
    bounds, best, selected = all_bounds(pools, dep, ent)
    catalog, reverse = {}, {}
    entry_rows = []
    for u, needs in sorted(ent.items()):
        ids = {}
        for role, pool in sorted(needs.items()):
            key = tuple(sorted(pool))
            if key not in reverse:
                pid = 'p%04d' % len(catalog)
                reverse[key] = pid
                catalog[pid] = list(key)
            ids[role] = reverse[key]
        entry_rows.append({'account': u, 'anchor_mask': mask(anchor[u]), 'required_or_pool_ids': ids})
    hist = Counter(mask(q) for q in anchor.values())
    base = hist[63] - hist[5]
    m = g.missing()
    selected_upper = bounds[best]['positive_gain_upper']
    return {'model': model, 'input_path': rel, 'input_sha256': pin['sha256'], 'input_bytes': pin['bytes'],
            'denominator': {'counted_USER_accounts': len(g.users), 'excluded_known_BOT_accounts': len(g.bots),
                            'missing_author_objects': len(m)},
            'counted_user_indices': sorted(g.users), 'excluded_bot_indices': sorted(g.bots),
            'missing_object_indices': sorted(m),
            'anchor_profiles': [[u, mask(anchor[u])] for u in sorted(anchor)],
            'anchor_histogram': {str(k): hist[k] for k in sorted(hist)},
            'anchor_DEV_MER': hist[5], 'anchor_all6': hist[63], 'anchor_F': base,
            'resource_classes': {r: sorted(pools[r]) for r in RESOURCES},
            'missing_objects_outside_six_classes': sorted(m - set().union(*pools.values())),
            'departures': [{'account': u, 'positive_singleton_objects': sorted(s)} for u, s in sorted(dep.items())],
            'all6_necessary_candidates': entry_rows, 'necessary_or_pool_catalog': catalog,
            'all_63_bounds': bounds, 'selected_bound_index': best, 'selected_certificate': selected,
            'selected_gain_upper': selected_upper, 'full_domain_F_upper': base + selected_upper}


def inside(path, root):
    return path == root or root in path.parents


def checked_inputs(root):
    manifest = root / 'EXPECTED_SCIENTIFIC_INPUTS.json'
    assert inside(manifest.resolve(), root), 'Manifest must resolve inside package root'
    blob = manifest.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == PIN_SHA, 'Input manifest identity mismatch'
    pins = json.loads(blob)['files']
    assert len(pins) == 103, 'Expected exactly 103 scientific input pins'
    for rel, pin in sorted(pins.items()):
        relative = Path(rel)
        assert not relative.is_absolute() and '..' not in relative.parts, 'Unsafe pinned path'
        path = (root / relative).resolve()
        assert inside(path, root) and path.is_file(), 'Missing or outside pinned input: ' + rel
        assert path.stat().st_size == pin['bytes'] and sha(path) == pin['sha256'], 'Input hash mismatch: ' + rel
    graph_pins = [(r, p) for r, p in sorted(pins.items())
                  if r.startswith('science/inputs/graphs/') and r.endswith('.json')]
    assert len(graph_pins) == 100, 'Expected all 100 original graphs'
    return graph_pins


def summarize(rows):
    summaries = {}
    assert len(rows) == 200
    for model in ('T', 'P'):
        own = [r for r in rows if r['model'] == model]
        assert len(own) == 100
        totals = Counter()
        for r in own:
            b = r['all_63_bounds'][r['selected_bound_index']]
            totals.update({'graphs': 1, 'counted_USER_accounts': r['denominator']['counted_USER_accounts'],
                           'excluded_BOT_accounts': r['denominator']['excluded_known_BOT_accounts'],
                           'missing_author_objects': r['denominator']['missing_author_objects'],
                           'anchor_DEV_MER': r['anchor_DEV_MER'], 'anchor_all6': r['anchor_all6'], 'anchor_F': r['anchor_F'],
                           'departure_candidates': sum(bool(e['positive_singleton_objects']) for e in r['departures']),
                           'departure_singleton_alternatives': sum(len(e['positive_singleton_objects']) for e in r['departures']),
                           'all6_necessary_candidates': len(r['all6_necessary_candidates']),
                           'selected_free_allowance': b['free'], 'selected_effective_charged_allowance': min(b['charged'], b['supply']),
                           'positive_gain_upper': r['selected_gain_upper'], 'full_domain_F_upper': r['full_domain_F_upper'],
                           'bounds_evaluated': len(r['all_63_bounds'])})
        summaries[model] = {**dict(totals), 'status': 'STRICT_ORDER_BOUND_PENDING_AUDIT' if totals['full_domain_F_upper'] < 0 else 'UNKNOWN',
                            'sharpness_claimed': False, 'minimum_budget_claimed': False,
                            'family_expansion_permitted': False}
    return summaries


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    if not __debug__:
        ap.error('Do not disable assertions (-O/PYTHONOPTIMIZE)')
    root, out = args.package_root.resolve(), args.out.resolve()
    assert root.is_dir(), 'Package root is not a directory'
    assert not inside(out, root), 'Output must be outside the input package'
    assert not out.exists() and not args.out.is_symlink(), 'Output already exists; never overwrite'
    graph_pins = checked_inputs(root)
    rows = []
    for rel, pin in graph_pins:
        g = read_graph(root / rel, pin)
        for model in ('T', 'P'):
            rows.append(encode(g, model, rel, pin))
    cert = {'schema_version': 1, 'analysis_id': 'tp_remaining_order_5_63_six_resource_v1',
            'target': {'A': 5, 'B': 63, 'objective': 'H_all6-H_DEV_MER'},
            'input_manifest_sha256': PIN_SHA, 'input_count': 103, 'model_graph_rows': 200,
            'subset_bound_count': 12600, 'resource_classes': list(RESOURCES),
            'models': summarize(rows), 'rows': rows}
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='tp-remaining-order-', dir=out.parent) as temp:
        temp = Path(temp)
        cp = temp / 'CERTIFICATE.json'
        cp.write_text(json.dumps(cert, indent=2) + '\n', encoding='utf-8')
        summary = {k: v for k, v in cert.items() if k != 'rows'}
        summary['certificate_sha256'] = sha(cp)
        (temp / 'SUMMARY.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        # Recheck every original scientific input before committing success.
        checked_inputs(root)
        assert not out.exists(), 'Output appeared during execution'
        os.rename(temp, out)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
