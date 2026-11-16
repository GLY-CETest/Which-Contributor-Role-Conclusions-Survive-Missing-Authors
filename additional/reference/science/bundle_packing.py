"""General unit-gain, account/object-disjoint bundle packing (standard library).

No graph parser, role evaluator, third-party solver, filesystem or network.
All non-singleton choices for every recipient are covered by branching.  At a
leaf, unselected recipients may take singleton bundles by bipartite matching.
Every explored node carries a matching/equal-size vertex-cover bound on the
relaxed residual incidence graph.  Pending work never receives exact=True.
"""
from collections import deque
import hashlib
import json
import math
import time


class _Stopped(Exception):
    pass


def normalize_families(families):
    """Canonicalize set families, rejecting ambiguous/non-integer identifiers."""
    if not isinstance(families, dict):
        raise ValueError("families must be a dict")
    out = {}
    for u, alternatives in families.items():
        if type(u) is not int:
            raise ValueError("recipient identifiers must be integers")
        if not isinstance(alternatives, (tuple, list)):
            raise ValueError("alternatives must be a list or tuple")
        values = set()
        for bundle in alternatives:
            if not isinstance(bundle, (tuple, list, set, frozenset)) or not bundle:
                raise ValueError("bundles must be nonempty finite object collections")
            if any(type(o) is not int for o in bundle):
                raise ValueError("object identifiers must be integers")
            if len(set(bundle)) != len(bundle):
                raise ValueError("a bundle cannot repeat an object")
            values.add(tuple(sorted(bundle)))
        out[u] = tuple(sorted(values, key=lambda b: (len(b), b)))
    return dict(sorted(out.items()))


def family_fingerprint(families):
    canonical = [[u, [list(b) for b in bs]] for u, bs in families.items()]
    return hashlib.sha256(json.dumps(canonical, separators=(",", ":")).encode()).hexdigest()


def _matching(adjacency, check):
    """Maximum matching by augmenting paths; certificate uses Konig's cover."""
    left, right = {}, {}
    for root in sorted(adjacency):
        check()
        queue = deque([root])
        seen_left, parent_right = {root}, {}
        found = None
        while queue and found is None:
            check()
            u = queue.popleft()
            for o in adjacency[u]:
                check()
                if o in parent_right:
                    continue
                parent_right[o] = u
                if o not in right:
                    found = o
                    break
                v = right[o]
                if v not in seen_left:
                    seen_left.add(v)
                    queue.append(v)
        if found is not None:
            o = found
            while True:
                check()
                u = parent_right[o]
                old = left.get(u)
                left[u], right[o] = o, u
                if old is None:
                    break
                o = old
    # Alternating reachability from unmatched left vertices.
    reachable_left = set(adjacency) - set(left)
    reachable_right = set()
    queue = deque(sorted(reachable_left))
    while queue:
        check()
        u = queue.popleft()
        for o in adjacency[u]:
            check()
            if left.get(u) == o or o in reachable_right:
                continue
            reachable_right.add(o)
            if o in right and right[o] not in reachable_left:
                reachable_left.add(right[o])
                queue.append(right[o])
    certificate = {
        "matching": [[u, o] for u, o in sorted(left.items())],
        "cover_recipients": sorted(set(adjacency) - reachable_left),
        "cover_objects": sorted(reachable_right),
    }
    if len(certificate["cover_recipients"]) + len(certificate["cover_objects"]) != len(left):
        raise AssertionError("Internal matching/cover mismatch")
    return certificate


def _adjacency(families, multi_index, position, selected, used, singleton_only, check):
    adjacency = {}
    for u, alternatives in families.items():
        check()
        if u in selected:
            continue
        objects = set()
        for bundle in alternatives:
            check()
            if len(bundle) > 1 and (singleton_only or multi_index[u] < position):
                continue
            if not used.isdisjoint(bundle):
                continue
            objects.update(bundle)
        if objects:
            adjacency[u] = tuple(sorted(objects))
    return adjacency


def _selection_record(selection):
    return [{"recipient": u, "bundle": list(b)} for u, b in sorted(selection.items())]


def solve(families, *, time_limit=None, max_nodes=None, clock=time.monotonic):
    """Return a legal incumbent and certified upper bound.

    `time_limit` is seconds for this call, including input normalization;
    `max_nodes` is the number of nodes whose bound computations may be started.
    Neither limit is an external process/RSS supervisor.  All input families
    must already be complete for the intended scientific objective.

    complete=True/exact=True requires every branch covered or validly pruned.
    A budget stop retains pending nodes, returns a conservative root incidence
    bound (or trivial account/object bound), and never claims exactness.
    """
    started = clock()
    if time_limit is not None and (type(time_limit) not in (int, float) or not math.isfinite(time_limit) or time_limit < 0):
        raise ValueError("time_limit must be finite and nonnegative")
    if max_nodes is not None and (type(max_nodes) is not int or max_nodes < 0):
        raise ValueError("max_nodes must be a nonnegative integer")
    families = normalize_families(families)
    multi = tuple(u for u, bs in families.items() if any(len(b) > 1 for b in bs))
    multi_index = {u: i for i, u in enumerate(multi)}
    all_objects = {o for bs in families.values() for b in bs for o in b}
    root_upper = min(sum(bool(bs) for bs in families.values()), len(all_objects))
    nodes = [{"id": 0, "parent": None, "decision": None, "status": "pending"}]
    # A state stores only choices selected on its path, not a whole assignment.
    stack = [(0, 0, {}, frozenset())]
    best = {}
    visited = 0
    stop = None

    def check_time():
        if time_limit is not None and clock() - started >= time_limit:
            raise _Stopped("time_limit")

    try:
        while stack:
            check_time()
            if max_nodes is not None and visited >= max_nodes:
                raise _Stopped("node_limit")
            node_id, position, selected, used = stack.pop()
            visited += 1
            node = nodes[node_id]
            adjacency = _adjacency(families, multi_index, position, selected, used, False, check_time)
            bound = _matching(adjacency, check_time)
            upper = len(selected) + len(bound["matching"])
            node["bound"] = bound
            node["upper"] = upper
            if node_id == 0:
                root_upper = upper
            if position == len(multi):
                residual = bound
            else:
                singleton_adjacency = _adjacency(families, multi_index, position, selected, used, True, check_time)
                residual = _matching(singleton_adjacency, check_time)
            candidate = {**selected, **{u: (o,) for u, o in residual["matching"]}}
            if len(candidate) > len(best):
                best = candidate
            if position == len(multi):
                node["status"] = "singleton_leaf"
                continue
            if upper <= len(best):
                node["status"] = "bound_pruned"
                continue
            u = multi[position]
            choices = [b for b in families[u] if len(b) > 1 and used.isdisjoint(b)]
            # All alternatives plus 'no multi'; that branch keeps singleton edges.
            choices.append(None)
            child_states = []
            child_ids = []
            for bundle in choices:
                check_time()
                child_id = len(nodes)
                decision = {"recipient": u, "bundle": None if bundle is None else list(bundle)}
                nodes.append({"id": child_id, "parent": node_id, "decision": decision, "status": "pending"})
                child_ids.append(child_id)
                if bundle is None:
                    child_states.append((child_id, position + 1, selected, used))
                else:
                    child_states.append((child_id, position + 1, {**selected, u: bundle}, used | frozenset(bundle)))
            node["status"] = "expanded"
            node["children"] = child_ids
            stack.extend(reversed(child_states))
        check_time()
    except _Stopped as exc:
        stop = str(exc)
    # Interrupted construction of children must not masquerade as coverage.
    # Pending nodes are allowed to have unattached provisional descendants; drop
    # only those nodes that have no path through a completed expansion.
    reachable = []
    pending_ids = [0]
    while pending_ids:
        nid = pending_ids.pop()
        reachable.append(nid)
        if nodes[nid]["status"] == "expanded":
            pending_ids.extend(reversed(nodes[nid]["children"]))
    keep = set(reachable)
    nodes = [n for n in nodes if n["id"] in keep]
    complete = stop is None and all(n["status"] != "pending" for n in nodes)
    if stop is None and not complete:
        raise AssertionError("Search ended with uncovered branch")
    return {
        "status": "complete" if complete else stop,
        "exact": complete,
        "lower": len(best),
        "upper": len(best) if complete else root_upper,
        "selection": _selection_record(best),
        "family_sha256": family_fingerprint(families),
        "certificate": {"kind": "general_multi_recipient_branching_with_matching_covers", "root": 0, "nodes": nodes},
        "stats": {"visited_nodes": visited, "recorded_nodes": len(nodes), "multi_recipients": len(multi),
                  "elapsed_seconds": clock() - started},
    }


def _require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify_selection(families, selection):
    """Return a normalized legal selection; does not infer family completeness."""
    families = normalize_families(families)
    selected, used = {}, set()
    for record in selection:
        u, values = record["recipient"], record["bundle"]
        _require(type(u) is int and u in families and u not in selected, "Invalid/repeated recipient")
        _require(isinstance(values, (list, tuple)) and all(type(o) is int for o in values), "Invalid bundle ids")
        b = tuple(values)
        _require(b in families[u], "Selected bundle not in family")
        _require(used.isdisjoint(b), "Selected bundles share an object")
        selected[u] = b
        used.update(b)
    return selected


def _verify_matching(adjacency, certificate):
    pairs = certificate["matching"]
    seen_u, seen_o = set(), set()
    for u, o in pairs:
        _require(type(u) is int and type(o) is int, "Noninteger matching pair")
        _require(u in adjacency and o in adjacency[u], "Matching uses absent edge")
        _require(u not in seen_u and o not in seen_o, "Matching repeats endpoint")
        seen_u.add(u); seen_o.add(o)
    cu, co = certificate["cover_recipients"], certificate["cover_objects"]
    _require(len(cu) == len(set(cu)) and len(co) == len(set(co)), "Cover repeats endpoint")
    _require(all(type(u) is int and u in adjacency for u in cu), "Invalid cover recipient")
    objects = {o for neighbors in adjacency.values() for o in neighbors}
    _require(all(type(o) is int and o in objects for o in co), "Invalid cover object")
    _require(len(cu) + len(co) == len(pairs), "Unequal matching/cover cardinality")
    cu, co = set(cu), set(co)
    _require(all(u in cu or o in co for u, neighbors in adjacency.items() for o in neighbors), "Uncovered incidence edge")
    return len(pairs)


def verify_certificate(families, result):
    """Check branch coverage and every bound without solving packing again.

    This verifier establishes correctness *for the supplied families*. Semantic
    completeness of a graph-to-family compiler is a separate obligation.
    """
    families = normalize_families(families)
    _require(result["family_sha256"] == family_fingerprint(families), "Family identity mismatch")
    selected = verify_selection(families, result["selection"])
    _require(type(result["lower"]) is int and result["lower"] == len(selected), "Incumbent cardinality mismatch")
    _require(type(result["upper"]) is int and result["lower"] <= result["upper"], "Invalid objective interval")
    complete = result["status"] == "complete"
    _require(result["exact"] is complete, "Exact flag/status mismatch")
    _require(complete or result["status"] in {"time_limit", "node_limit"}, "Unknown termination status")
    cert = result["certificate"]
    _require(cert["kind"] == "general_multi_recipient_branching_with_matching_covers" and cert["root"] == 0, "Unknown certificate")
    records = cert["nodes"]
    nodes = {n["id"]: n for n in records}
    _require(len(nodes) == len(records) and 0 in nodes and all(type(k) is int for k in nodes), "Duplicate/missing/noninteger tree node")
    _require(nodes[0]["parent"] is None and nodes[0]["decision"] is None, "Bad tree root")
    multi = tuple(u for u, bs in families.items() if any(len(b) > 1 for b in bs))
    multi_index = {u: i for i, u in enumerate(multi)}
    seen = set()
    stack = [(0, 0, {}, frozenset())]
    root_upper = min(sum(bool(bs) for bs in families.values()), len({o for bs in families.values() for b in bs for o in b}))
    pending = 0
    while stack:
        nid, position, chosen, used = stack.pop()
        _require(nid in nodes and nid not in seen, "Broken/cyclic tree")
        seen.add(nid)
        node = nodes[nid]
        status = node["status"]
        _require(status in {"pending", "expanded", "bound_pruned", "singleton_leaf"}, "Unknown node status")
        if "bound" in node:
            # Deliberately regenerate admissible incidence here rather than
            # call the solver's adjacency builder. Earlier skipped recipients
            # may still use singleton alternatives; later recipients may use
            # any compatible bundle, and selected recipients are unavailable.
            undecided = set(multi[position:])
            adjacency = {}
            for account in families:
                if account in chosen:
                    continue
                eligible = [alternative for alternative in families[account]
                            if (len(alternative) == 1 or account in undecided)
                            and not any(obj in used for obj in alternative)]
                incident = sorted({obj for alternative in eligible for obj in alternative})
                if incident:
                    adjacency[account] = tuple(incident)
            upper = len(chosen) + _verify_matching(adjacency, node["bound"])
            _require(node["upper"] == upper, "Node bound value mismatch")
            if nid == 0:
                root_upper = upper
        else:
            _require(status == "pending", "Processed node lacks bound")
            upper = None
        if status == "pending":
            _require(not node.get("children"), "Pending node claims branch coverage")
            pending += 1
            continue
        if status in {"bound_pruned", "singleton_leaf"}:
            _require(not node.get("children"), "Terminal node has children")
            _require(upper <= result["lower"], "Terminal bound exceeds incumbent")
            if status == "singleton_leaf":
                _require(position == len(multi), "Leaf has undecided multi choices")
            continue
        _require(position < len(multi), "Expanded singleton leaf")
        u = multi[position]
        choices = [b for b in families[u] if len(b) > 1 and used.isdisjoint(b)] + [None]
        children = node["children"]
        _require(len(children) == len(choices) and len(set(children)) == len(children), "Incomplete/duplicate branch alternatives")
        for child, bundle in zip(children, choices):
            _require(child in nodes and nodes[child]["parent"] == nid, "Broken parent pointer")
            expected = {"recipient": u, "bundle": None if bundle is None else list(bundle)}
            _require(nodes[child]["decision"] == expected, "Wrong branch decision")
            if bundle is None:
                stack.append((child, position + 1, chosen, used))
            else:
                stack.append((child, position + 1, {**chosen, u: bundle}, used | frozenset(bundle)))
    _require(seen == set(nodes), "Unreachable certificate nodes")
    if complete:
        _require(pending == 0 and result["upper"] == result["lower"], "Incomplete exact proof")
    else:
        # A final timer check may fire after all nodes complete; still no exact
        # claim is made, and the independently checked root bound remains safe.
        _require(result["upper"] == root_upper, "Uncertified partial upper bound")
    return {"status": "pass", "family_sha256": result["family_sha256"],
            "lower": result["lower"], "upper": result["upper"], "exact": complete,
            "checked_nodes": len(nodes), "pending_nodes": pending,
            "scope": "packing over supplied families; no graph semantics claimed"}
