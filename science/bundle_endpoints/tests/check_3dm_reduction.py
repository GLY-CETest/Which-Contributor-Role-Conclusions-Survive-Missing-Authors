#!/usr/bin/env python3
"""New stdlib exhaustive illustrations of the proposed R/3DM reduction.

No supplied numerical code, empirical inputs, or other analysis module is used.
This is finite validation of the explicit construction, not a hardness proof.
"""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import argparse
import hashlib
import json

HERE = None
ROLE_NAMES = ("DEV", "REP", "MER", "REV", "COM", "CHE")
DEV, REP, MER, REV, COM, CHE = (1 << i for i in range(6))
EXTERNAL = -1


def construct(universe, triples):
    """Account 0 owns fixed Issue+unmerged Commit; account i+1 is triple i."""
    assert len(set(universe)) == len(universe)
    assert len(set(triples)) == len(triples)
    pos = {element: i + 2 for i, element in enumerate(universe)}
    accounts = tuple(range(len(triples) + 1))
    kinds = {0: "ISSUE", 1: "COMMIT"}
    kinds.update({i: "COMMENT" for i in pos.values()})
    known = {0: 0, 1: 0}
    parent = {i: 0 for i in pos.values()}
    reactions = {i + 1: tuple(pos[e] for e in triple)
                 for i, triple in enumerate(triples)}
    assert all(len(set(x)) == 3 for x in reactions.values())
    return accounts, kinds, known, parent, set(), reactions


def evaluate_R(graph, missing_authors):
    """Full six-role route interpreter, independent of the packing function."""
    accounts, kinds, known, parent, merged, reactions = graph
    authors = dict(known)
    authors.update(missing_authors)
    assert set(authors) == set(kinds)
    assert all(a in accounts or a == EXTERNAL for a in authors.values())
    roles = {u: 0 for u in accounts}
    for o, u in authors.items():
        if u == EXTERNAL:
            continue
        typ = kinds[o]
        if typ == "ISSUE":
            roles[u] |= REP
        elif typ == "PULL":
            roles[u] |= DEV
        elif typ == "REVIEW":
            roles[u] |= REV
        elif typ == "COMMIT":
            roles[u] |= MER if o in merged else DEV
        elif typ == "COMMENT" and o in parent:
            p = parent[o]
            if kinds[p] not in {"ISSUE", "PULL", "REVIEW"}:
                continue
            if authors[p] == u:
                roles[u] |= {"ISSUE": REP, "PULL": DEV, "REVIEW": REV}[kinds[p]]
            else:
                roles[u] |= COM
    for u, targets in reactions.items():
        if any(authors[o] != u for o in targets):
            roles[u] |= CHE
    return roles


def packing_optimum(triples):
    best = 0
    witness = ()
    for mask in range(1 << len(triples)):
        chosen = tuple(i for i in range(len(triples)) if mask >> i & 1)
        flat = [e for i in chosen for e in triples[i]]
        if len(flat) == len(set(flat)) and len(chosen) > best:
            best, witness = len(chosen), chosen
    return best, witness


def check_instance(name, universe, triples):
    graph = construct(universe, triples)
    accounts, kinds, known, parent, merged, reactions = graph
    objects = tuple(sorted(set(kinds) - set(known)))
    anchor = evaluate_R(graph, {o: EXTERNAL for o in objects})
    assert anchor[0] == DEV | REP
    assert all(anchor[u] == CHE for u in accounts if u)
    expected, chosen = packing_optimum(triples)
    best = -1
    world_count = 0
    histogram = Counter()
    min_internal_for_gain = {}
    best_assignment = None
    candidate_choices = (EXTERNAL,) + accounts
    for values in product(candidate_choices, repeat=len(objects)):
        world_count += 1
        assignment = dict(zip(objects, values))
        actual = evaluate_R(graph, assignment)
        assert actual[0] == DEV | REP
        assert all(actual[u] in {CHE, COM | CHE, COM} for u in accounts if u)
        assert not any(mask == REP for mask in actual.values())
        winners = tuple(u for u, mask in actual.items() if mask == COM)
        complete_target_owners = tuple(u for u, targets in reactions.items()
                                      if all(assignment[o] == u for o in targets))
        assert winners == complete_target_owners
        targets = [o for u in winners for o in reactions[u]]
        assert len(targets) == len(set(targets)) == 3 * len(winners)
        objective = sum(mask == COM for mask in actual.values()) - sum(mask == REP for mask in actual.values())
        assert objective == len(winners) <= expected
        internal = sum(a != EXTERNAL for a in values)
        assert internal >= 3 * objective
        min_internal_for_gain[objective] = min(internal, min_internal_for_gain.get(objective, internal))
        histogram[objective] += 1
        if objective > best:
            best, best_assignment = objective, values
    assert best == expected
    assert all(min_internal_for_gain[gain] == 3 * gain for gain in range(expected + 1))
    # Explicit lifting of a maximum disjoint family, with leftovers external.
    lifted = {o: EXTERNAL for o in objects}
    for i in chosen:
        for o in reactions[i + 1]:
            assert lifted[o] == EXTERNAL
            lifted[o] = i + 1
    actual = evaluate_R(graph, lifted)
    assert sum(mask == COM for mask in actual.values()) == expected
    assert sum(a != EXTERNAL for a in lifted.values()) == 3 * expected
    # Every singleton author change is nonpositive when all bundles have size 3.
    singleton_edges = 0
    for o in objects:
        for u in accounts:
            one = {x: EXTERNAL for x in objects}; one[o] = u
            roles = evaluate_R(graph, one)
            delta = sum(mask == COM for mask in roles.values()) - sum(mask == REP for mask in roles.values())
            singleton_edges += delta > 0
    assert singleton_edges == 0
    # The coordinatewise role envelope admits COM-only for every set account.
    typed_upper = min(len(objects), len(triples))
    return {"name": name, "universe": list(universe), "triples": [list(t) for t in triples],
            "worlds": world_count, "exact_endpoint": best, "packing_optimum": expected,
            "typed_upper": typed_upper, "typed_slack": typed_upper - best,
            "positive_singleton_edges": singleton_edges,
            "objective_histogram": dict(sorted(histogram.items())),
            "minimum_internal_assignments_by_gain": dict(sorted(min_internal_for_gain.items())),
            "packing_witness_triple_indices": list(chosen),
            "lifted_assignment_by_object_index": lifted,
            "anchor_roles": {u: [r for i, r in enumerate(ROLE_NAMES) if mask >> i & 1] for u, mask in anchor.items()}}


def main():
    global HERE
    if not __debug__:
        raise SystemExit("Optimized mode is unsupported for assertion-based scientific fixtures.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("--out must be absent or empty")
    args.out.mkdir(parents=True,exist_ok=True)
    HERE=args.out
    universe = ("x0", "x1", "y0", "y1", "z0", "z1")
    all_triples = tuple(product(universe[:2], universe[2:4], universe[4:]))
    rows = []
    for size in range(4):
        for indices in combinations(range(8), size):
            triples = tuple(all_triples[i] for i in indices)
            rows.append(check_instance("all_2x2x2_families_size_le3_" + "_".join(map(str, indices)), universe, triples))
    # Four pairwise intersecting triples: even charging three objects per event
    # leaves an incidence conflict (floor(6/3)=2 versus exact endpoint 1).
    rows.append(check_instance("four_pairwise_intersecting_triples", universe,
                               (all_triples[0], all_triples[3], all_triples[5], all_triples[6])))
    rows.append(check_instance("one_triple_and_unused_element", ("x0", "y0", "z0", "unused"),
                               (("x0", "y0", "z0"),)))
    result = {"status": "all role, completion, packing, singleton and budget checks passed",
              "synthetic_scope": "new illustrative finite constructions, not corpus data or proof by enumeration",
              "instances": len(rows), "worlds": sum(r["worlds"] for r in rows),
              "minimum_exact_endpoint": min(r["exact_endpoint"] for r in rows),
              "maximum_exact_endpoint": max(r["exact_endpoint"] for r in rows),
              "instances_with_typed_slack": sum(r["typed_slack"] > 0 for r in rows),
              "all_positive_singleton_edge_counts_zero": all(r["positive_singleton_edges"] == 0 for r in rows),
              "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "results": rows}
    (HERE / "R_3DM_reduction_check_results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "results"}, indent=2))
    print(json.dumps(rows[-2], indent=2))


if __name__ == "__main__":
    main()
