#!/usr/bin/env python3
"""Bounded, fixed-data descriptive replay. Standard library; no solver/network."""
from pathlib import Path
from collections import Counter, defaultdict
from statistics import median
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ROLES = ('developer', 'reporter', 'merger', 'reviewer', 'commenter', 'cheerleader')
BIT = {r: 1 << i for i, r in enumerate(ROLES)}
CODING_MASK = sum(BIT[r] for r in ('developer', 'merger', 'reviewer'))
NONCODING_MASK = 63 ^ CODING_MASK
OWN = {'ISSUE': 'reporter', 'PULL': 'developer', 'REVIEW': 'reviewer'}
ELIGIBLE = set(OWN) | {'COMMENT', 'COMMIT'}
MODEL_KEYS = {'T': 'table_issue', 'P': 'prose_pull_review'}
STATUS_R = {'single_majority_in_every_completion': 'robust_majority',
            'no_single_majority_in_any_completion': 'robust_nonmajority',
            'both_majority_answers_attained': 'both_attained',
            'unresolved_with_sound_bounds': 'unknown'}
CHECKS = Counter()
INPUTS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    INPUTS[str(path.relative_to(ROOT))] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    return path


def read(path):
    return json.loads(bind(path).read_text())


def dump(name, obj):
    p = HERE / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, sort_keys=True) + '\n')


def write_csv(name, rows):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (HERE / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for row in rows:
            w.writerow({k: json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v for k, v in row.items()})


def role_names(mask):
    return [r for r in ROLES if mask & BIT[r]]


def stats(mm):
    s = sum(m.bit_count() == 1 for m in mm.values())
    t = sum(m.bit_count() >= 2 for m in mm.values())
    return {'population': len(mm), 'nonempty': s + t, 'single': s, 'multi': t,
            'zero_profile': len(mm) - s - t, 'margin': s - t,
            'cross': sum(bool(m & CODING_MASK) and bool(m & NONCODING_MASK) for m in mm.values())}


def status(bounds):
    return 'robust_majority' if bounds[0] > 0 else ('robust_nonmajority' if bounds[1] <= 0 else 'undecided')


def nested_certificates(obj, prefix=''):
    if isinstance(obj, dict):
        if isinstance(obj.get('assignments'), dict):
            yield prefix, obj
        for key, value in obj.items():
            yield from nested_certificates(value, prefix + '/' + key)
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from nested_certificates(value, prefix + '/' + str(i))


class Graph:
    def __init__(self, path):
        raw = read(path)[1]['graphJSON'][1]
        self.path = str(path.relative_to(ROOT))
        self.hash = INPUTS[self.path]['sha256']
        self.address = raw['sortedNodeAddresses']
        self.present = {n['index'] for n in raw['nodes']}
        self.kind = {i: (self.address[i][3] if self.address[i][2] == 'USERLIKE' else self.address[i][2]) for i in self.present}
        self.all = {i for i in self.present if self.kind[i] in ('USER', 'BOT')}
        self.users = {i for i in self.present if self.kind[i] == 'USER'}
        self.auth, self.raw_auth, self.parent, self.reactions = [defaultdict(set) for _ in range(4)]
        self.merged = set()
        self.edges = []
        for i, e in enumerate(raw['edges']):
            a, b, k = e['srcIndex'], e['dstIndex'], e['address'][2]
            if k == 'AUTHORS':
                self.raw_auth[b].add(a)
            if a not in self.present or b not in self.present:
                continue
            self.edges.append((i, a, b, k))
            if k == 'AUTHORS':
                self.auth[b].add(a)
            elif k == 'HAS_PARENT':
                self.parent[a].add(b)
            elif k == 'MERGED_AS' and self.kind[a] == 'PULL':
                self.merged.add(b)
            elif k == 'REACTS':
                self.reactions[b].add(a)
        self.missing = sorted(o for o in self.present if self.kind[o] in ELIGIBLE and not self.raw_auth[o])
        self.missing_set = set(self.missing)
        self.authored_objects = sorted(o for o in self.auth if self.auth[o])
        self.outside = {o: -1 for o in self.missing}
        self.comparison = set()
        for _, a, o, k in self.edges:
            if a not in self.all:
                continue
            if k == 'AUTHORS' and self.kind[o] == 'COMMENT':
                self.comparison.update(p for p in self.parent[o] if self.kind[p] in OWN and p in self.missing_set)
            elif k == 'REACTS' and self.kind[o] in set(OWN) | {'COMMENT'} and o in self.missing_set:
                self.comparison.add(o)
        assert all(a in self.all for owners in self.auth.values() for a in owners)
        assert all(len(owners) == 1 for owners in self.auth.values() if owners)
        assert all(len([p for p in self.parent[o] if self.kind[p] in OWN]) <= 1 for o in self.present if self.kind[o] == 'COMMENT')
        CHECKS['graph_topology'] += 1

    def population(self, model):
        return self.all if model == 'R' else self.users

    def direct(self, obj):
        return ('merger' if obj in self.merged else 'developer') if self.kind[obj] == 'COMMIT' else OWN.get(self.kind[obj])

    def nonowner_role(self, model, parent):
        kind = self.kind[parent]
        if model == 'R' or kind == 'ISSUE':
            return 'commenter'
        if model == 'P' and kind == 'PULL':
            return 'reviewer'
        return None

    def evaluate(self, model, assignment):
        pop = self.population(model)
        assert set(assignment) == self.missing_set
        assert all(a == -1 or a in pop for a in assignment.values())
        out = dict.fromkeys(sorted(pop), 0)
        def owners(obj):
            return {assignment[obj]} if obj in assignment else self.auth[obj]
        for obj in self.authored_objects + self.missing:
            for a in owners(obj):
                if a not in pop:
                    continue
                direct = self.direct(obj)
                if direct:
                    out[a] |= BIT[direct]
                elif self.kind[obj] == 'COMMENT':
                    for p in self.parent[obj]:
                        if self.kind[p] not in OWN:
                            continue
                        pa = owners(p)
                        role = OWN[self.kind[p]] if a in pa else self.nonowner_role(model, p)
                        # Missing objects have one completed owner; known parents have one valid owner.
                        if role and (a in pa or model == 'R' or any(x != a for x in pa)):
                            out[a] |= BIT[role]
        for obj, actors in self.reactions.items():
            if self.kind[obj] not in set(OWN) | {'COMMENT'}:
                continue
            oa = owners(obj)
            for a in actors & pop:
                if a not in oa and (model == 'R' or any(x != a for x in oa)):
                    out[a] |= BIT['cheerleader']
        CHECKS['full_graph_replays'] += 1
        return out

    def floor_ceiling(self, model):
        pop = self.population(model)
        floor = dict.fromkeys(sorted(pop), 0)
        for obj in self.authored_objects:
            for a in self.auth[obj] & pop:
                dr = self.direct(obj)
                if dr:
                    floor[a] |= BIT[dr]
                elif self.kind[obj] == 'COMMENT':
                    for p in self.parent[obj]:
                        if self.kind[p] not in OWN or p in self.missing_set:
                            continue
                        role = OWN[self.kind[p]] if a in self.auth[p] else self.nonowner_role(model, p)
                        if role and (a in self.auth[p] or model == 'R' or any(x != a for x in self.auth[p])):
                            floor[a] |= BIT[role]
        for obj, actors in self.reactions.items():
            if self.kind[obj] not in set(OWN) | {'COMMENT'} or obj in self.missing_set:
                continue
            for a in actors & pop:
                if a not in self.auth[obj] and (model == 'R' or any(x != a for x in self.auth[obj])):
                    floor[a] |= BIT['cheerleader']
        upper = floor.copy()
        for obj in self.authored_objects:
            if self.kind[obj] != 'COMMENT':
                continue
            for a in self.auth[obj] & pop:
                for p in self.parent[obj]:
                    if p in self.missing_set and self.kind[p] in OWN:
                        upper[a] |= BIT[OWN[self.kind[p]]]
                        nr = self.nonowner_role(model, p)
                        if nr:
                            upper[a] |= BIT[nr]
        for obj, actors in self.reactions.items():
            if obj in self.missing_set and self.kind[obj] in set(OWN) | {'COMMENT'}:
                for a in actors & pop:
                    upper[a] |= BIT['cheerleader']
        global_direct = 0
        for obj in self.missing:
            dr = self.direct(obj)
            if dr:
                global_direct |= BIT[dr]
            elif self.kind[obj] == 'COMMENT':
                for p in self.parent[obj]:
                    if self.kind[p] not in OWN:
                        continue
                    nr = self.nonowner_role(model, p)
                    for a in pop:
                        if p in self.missing_set or a in self.auth[p]:
                            upper[a] |= BIT[OWN[self.kind[p]]]
                        if nr and (p in self.missing_set or (a not in self.auth[p] and (model == 'R' or self.auth[p]))):
                            upper[a] |= BIT[nr]
        for a in pop:
            upper[a] |= global_direct
        return floor, upper

