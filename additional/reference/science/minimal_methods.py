"""New parameterized L0/L1 only. No CLI, file writes, original-package imports.

Production representation: object tables and six-bit masks. The independent
checker intentionally does not import this module or reuse CompiledSlice.
"""
from collections import Counter, defaultdict

DEV, REP, MER, REV, COM, CHE = 1, 2, 4, 8, 16, 32
DIRECT = {"PULL": DEV, "ISSUE": REP, "REVIEW": REV}
ELIGIBLE = set(DIRECT) | {"COMMIT", "COMMENT"}
REACTABLE = set(DIRECT) | {"COMMENT"}
MODELS = ("R", "T", "P")
EXTERNAL = -1
QUERY_PAIRS = {"CHE_only_gt_REP_only": (CHE, REP),
               "REP_only_gt_COM_only": (REP, COM)}


def require(test, detail):
    if not test:
        raise ValueError(detail)


class CompiledSlice:
    def __init__(self, graph, manifest):
        self.addresses = graph["sortedNodeAddresses"]
        present = {r["index"] for r in graph["nodes"]}
        self.primary = frozenset(manifest["primary_node_indices"])
        self.accounts = frozenset(manifest["U_R_indices"])
        self.humans = frozenset(manifest["U_TP_indices"])
        require(self.primary <= present and self.accounts <= present, "Nonpresent slice node")
        require(self.humans == {i for i in self.accounts if self.addresses[i][3] == "USER"},
                "T/P must be the fixed USER population")
        self.kinds = {i: self.addresses[i][2] for i in self.primary
                      if self.addresses[i][:2] == ["sourcecred", "github"]
                      and self.addresses[i][2] in ELIGIBLE}
        self.known = {i: set() for i in self.kinds}
        self.parents = defaultdict(set)
        self.reacts = defaultdict(set)
        self.merged = set()
        expected_edges = []
        for ei, e in enumerate(graph["edges"]):
            s, t, rel = e["srcIndex"], e["dstIndex"], e["address"][2]
            if rel not in {"AUTHORS", "HAS_PARENT", "REACTS", "MERGED_AS"}:
                continue
            if s not in self.primary and t not in self.primary:
                continue
            require(s in present and t in present, "Invalid role endpoint")
            if rel in {"AUTHORS", "REACTS"}:
                require(s in self.accounts and t in self.kinds, "Role edge outside slice/actor domain")
            else:
                require(s in self.primary and t in self.primary, "Cross-boundary role dependency")
            expected_edges.append(ei)
            if rel == "AUTHORS":
                self.known[t].add(s)
            elif rel == "HAS_PARENT" and self.kinds.get(s) == "COMMENT" and self.kinds.get(t) in DIRECT:
                self.parents[s].add(t)
            elif rel == "REACTS" and self.kinds[t] in REACTABLE:
                self.reacts[s].add(t)
            elif rel == "MERGED_AS":
                require(self.kinds.get(s) == "PULL" and self.kinds.get(t) == "COMMIT", "Bad merge types")
                self.merged.add(t)
        require(expected_edges == manifest["role_edge_indices"], "Role edge projection mismatch")
        self.known = {i: frozenset(v) for i, v in self.known.items()}
        self.parents = {i: frozenset(v) for i, v in self.parents.items()}
        self.reacts = {i: frozenset(v) for i, v in self.reacts.items()}
        self.missing = tuple(sorted(i for i in self.kinds if not self.known[i]))
        self.missing_set = frozenset(self.missing)

    def population(self, model):
        require(model in MODELS, "Unknown role model")
        return self.accounts if model == "R" else self.humans

    def direct(self, obj):
        kind = self.kinds[obj]
        return (MER if obj in self.merged else DEV) if kind == "COMMIT" else DIRECT.get(kind, 0)

    def other_comment(self, parent, model):
        kind = self.kinds[parent]
        return COM if model == "R" or kind == "ISSUE" else REV if model == "P" and kind == "PULL" else 0

    def evaluate(self, model, assignment):
        population = self.population(model)
        require(set(assignment) == self.missing_set, "Require complete assignment over all missing slots")
        require(all(type(u) is int and (u == EXTERNAL or u in population) for u in assignment.values()),
                "Recipient outside fixed model population")
        auth = {o: frozenset({assignment[o]}) if o in self.missing_set else v
                for o, v in self.known.items()}
        roles = {u: 0 for u in population}
        for o in self.kinds:
            for u in auth[o] & population:
                roles[u] |= self.direct(o)
                if self.kinds[o] == "COMMENT":
                    for parent in self.parents.get(o, ()):
                        if u in auth[parent]:
                            roles[u] |= self.direct(parent)
                        elif model == "R" or auth[parent]:
                            roles[u] |= self.other_comment(parent, model)
        for u in population:
            if any(u not in auth[t] and (model == "R" or auth[t]) for t in self.reacts.get(u, ())):
                roles[u] |= CHE
        return roles

    def anchor_envelopes(self, model):
        population = self.population(model)
        anchor = self.evaluate(model, {o: EXTERNAL for o in self.missing})
        lo = {u: 0 for u in population}
        hi = {u: 0 for u in population}
        for o in self.kinds:
            known_actors = self.known[o] & population
            possible_actors = population if o in self.missing_set else known_actors
            direct = self.direct(o)
            if direct:
                for u in known_actors:
                    lo[u] |= direct
                for u in possible_actors:
                    hi[u] |= direct
            if self.kinds[o] == "COMMENT":
                for parent in self.parents.get(o, ()):
                    for u in possible_actors:
                        if parent in self.missing_set:
                            hi[u] |= self.direct(parent) | self.other_comment(parent, model)
                        else:
                            route = self.direct(parent) if u in self.known[parent] else self.other_comment(parent, model)
                            hi[u] |= route
                            if u in known_actors:
                                lo[u] |= route
        for u in population:
            for target in self.reacts.get(u, ()):
                if target in self.missing_set:
                    hi[u] |= CHE
                elif u not in self.known[target]:
                    lo[u] |= CHE
            hi[u] |= lo[u]
            require(lo[u] & ~anchor[u] == 0 and anchor[u] & ~hi[u] == 0, "Anchor outside envelope")
        return anchor, lo, hi


def objectives(roles):
    counts = Counter(roles.values())
    return {"strict_single_role_majority": sum(1 if q.bit_count() == 1 else -1 if q else 0
                                                for q in roles.values()),
            **{query: counts[b] - counts[a] for query, (a, b) in QUERY_PAIRS.items()}}


def label(query, lower, upper):
    if query == "strict_single_role_majority":
        return "universal_true" if lower > 0 else "universal_false" if upper <= 0 else "unresolved"
    return "universal_true" if upper < 0 else "universal_false" if lower >= 0 else "unresolved"


def envelope_pair_upper(anchor, lo, hi, a, b, missing):
    gains = []
    for u, q in anchor.items():
        max_contribution = 1 if lo[u] & ~b == 0 and b & ~hi[u] == 0 else -1 if lo[u] == hi[u] == a else 0
        gain = max_contribution - (int(q == b) - int(q == a))
        require(gain in (0, 1, 2), "Invalid envelope gain")
        gains.append(gain)
    h = Counter(anchor.values())
    return h[b] - h[a] + sum(sorted(gains, reverse=True)[:missing])


def audit_simple(compiled, model):
    anchor, lo, hi = compiled.anchor_envelopes(model)
    value = objectives(anchor)
    n, m = len(anchor), len(compiled.missing)
    l0 = {}
    l1 = {}
    d0 = value["strict_single_role_majority"]
    l0["strict_single_role_majority"] = (max(-n, d0 - 2*m), min(n, d0 + 2*m))
    low = sum(-1 if hi[u].bit_count() >= 2 else 1 if lo[u] else 0 for u in anchor)
    high = sum(-1 if lo[u].bit_count() >= 2 else 1 if hi[u] else 0 for u in anchor)
    l1["strict_single_role_majority"] = (max(low, l0["strict_single_role_majority"][0]),
                                        min(high, l0["strict_single_role_majority"][1]))
    h = Counter(anchor.values())
    def count_upper(a, b):
        return h[b] - h[a] + 2*min(m, h[a]) + min(max(0, m-h[a]), n-h[a]-h[b])
    for query, (a, b) in QUERY_PAIRS.items():
        l0[query] = (-count_upper(b, a), count_upper(a, b))
        l1[query] = (max(l0[query][0], -envelope_pair_upper(anchor, lo, hi, b, a, m)),
                     min(l0[query][1], envelope_pair_upper(anchor, lo, hi, a, b, m)))
    rows = {}
    for query in value:
        rows[query] = {"anchor": value[query]}
        for layer, intervals in (("L0", l0), ("L1", l1)):
            lower, upper = intervals[query]
            require(lower <= value[query] <= upper, "Anchor outside query interval")
            rows[query][layer] = {"lower": lower, "upper": upper,
                                  "classification": label(query, lower, upper),
                                  "exact": False, "status": "computed_pending_independent_check"}
        rows[query]["L2"] = {"status": "not_implemented"}
        rows[query]["L3"] = {"status": "not_implemented"}
    return {"anchor_profiles": anchor, "floor_profiles": lo, "ceiling_profiles": hi,
            "population": n, "missing": m, "queries": rows}
