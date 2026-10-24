#!/usr/bin/env python3
"""Exhaustive synthetic bundle-overlap check; no empirical inputs are read.

Enumerate all families of 1--3 distinct nonempty subsets of 1--4 Comments.
Comments have one known Issue parent owned by a permanent DEV--REP account.
One other counted account reacts to each subset. Its minimal COM-only arrival
bundle is exactly that subset. All accounts and the external category remain
legal author recipients. Reuse the archived raw R/T/P evaluator and T/P bundle
compiler, with independent enumeration of feasible disjoint bundle families.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
from itertools import combinations, product
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
EXT = -1
DEV, REP, COM, CHE = 1, 2, 16, 32


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def make_graph(m, family):
    n = len(family)
    # 0 owns fixed Issue+Commit. Candidate account i+1 reacts to family[i].
    users = tuple(range(n + 1))
    issue, commit = n + 1, n + 2
    comments = tuple(range(n + 3, n + 3 + m))
    addresses = [["sourcecred", "github", "USERLIKE", "USER", str(u)] for u in users]
    addresses += [["sourcecred", "github", "ISSUE", "parent"],
                  ["sourcecred", "github", "COMMIT", "known-unmerged"]]
    addresses += [["sourcecred", "github", "COMMENT", str(i)] for i in range(m)]
    edges = []
    def edge(tag, src, dst):
        edges.append({"address": ["sourcecred", "github", tag, str(len(edges))],
                      "srcIndex": src, "dstIndex": dst})
    edge("AUTHORS", 0, issue)
    edge("AUTHORS", 0, commit)
    for c in comments:
        edge("HAS_PARENT", c, issue)
    for i, bundle in enumerate(family):
        for c in bundle:
            edge("REACTS", i + 1, comments[c])
    graph = ["synthetic-overlap-v1", {"graphJSON": ["synthetic-sourcecred-shape-v1", {
        "sortedNodeAddresses": addresses,
        "nodes": [{"index": i} for i in range(len(addresses))], "edges": edges}]}]
    kinds = {issue: "ISSUE", commit: "COMMIT", **{c: "COMMENT" for c in comments}}
    authors = {issue: 0, commit: 0, **{c: EXT for c in comments}}
    reactions = {i + 1: {comments[c] for c in b} for i, b in enumerate(family)}
    compiler_data = (addresses, set(users), set(), kinds, authors, set(comments),
                     set(comments), {c: issue for c in comments}, set(), reactions)
    return graph, users, comments, compiler_data


def exact_packing(family):
    best, chosen = 0, ()
    for k in range(len(family) + 1):
        for indices in combinations(range(len(family)), k):
            elements = [o for i in indices for o in family[i]]
            if len(elements) == len(set(elements)) and k > best:
                best, chosen = k, indices
    return best, chosen


def scalar_capacity(m, family):
    # Retain each bundle's cardinality but drop object incidence conflicts.
    total, count = 0, 0
    for size in sorted(map(len, family)):
        if total + size > m:
            break
        total += size
        count += 1
    return count


def check_fixture(index, m, family, out, raw_module, compiler):
    graph, users, comments, data = make_graph(m, family)
    name = f"fixture_{index:04d}"
    path = out / "graphs" / (name + ".json")
    write_json(path, graph)
    raw = raw_module.Raw(path)
    assert raw.missing == list(comments)
    expected_columns = {(i + 1, frozenset(comments[c] for c in b)) for i, b in enumerate(family)}
    for model in ("T", "P"):
        anchor, singles, multiple, _ = compiler.roles_and_columns(data, model)
        columns = {(u, frozenset([o])) for o, recipients in singles.items() for u in recipients}
        columns.update((u, frozenset(bundle)) for u, bundle in multiple)
        assert columns == expected_columns, (name, model, columns, expected_columns)
        assert anchor[0] == {"DEV", "REP"}
        assert all(anchor[u] == {"CHE"} for u in users[1:])
    exact, chosen = exact_packing(family)
    maxima = {model: -1 for model in ("R", "T", "P")}
    histograms = {model: Counter() for model in maxima}
    worlds = 0
    first_maximum = None
    for values in product((EXT,) + users, repeat=m):
        assignment = dict(zip(comments, values))
        expected_winners = {i + 1 for i, b in enumerate(family) if all(values[c] == i + 1 for c in b)}
        model_roles = []
        for model in maxima:
            roles = raw.evaluate(model, assignment)
            model_roles.append(roles)
            assert roles[0] == DEV | REP
            assert all(roles[u] in {CHE, COM | CHE, COM} for u in users[1:])
            assert {u for u, mask in roles.items() if mask == COM} == expected_winners
            score = sum(mask == COM for mask in roles.values()) - sum(mask == REP for mask in roles.values())
            histograms[model][score] += 1
            maxima[model] = max(maxima[model], score)
            assert score <= exact
        assert model_roles[0] == model_roles[1] == model_roles[2]
        if len(expected_winners) == exact and first_maximum is None:
            first_maximum = assignment
        worlds += 1
    assert all(value == exact for value in maxima.values())
    assert histograms["R"] == histograms["T"] == histograms["P"]
    lifted = {o: EXT for o in comments}
    for i in chosen:
        for c in family[i]:
            assert lifted[comments[c]] == EXT
            lifted[comments[c]] = i + 1
    assert all(sum(v == COM for v in raw.evaluate(model, lifted).values()) == exact for model in maxima)
    size_bound = scalar_capacity(m, family)
    typed_bound = min(m, len(family))
    assert exact <= size_bound <= typed_bound <= len(family)
    overlap_pairs = sum(bool(set(a) & set(b)) for a, b in combinations(family, 2))
    return {"fixture": name, "missing_comments": m, "candidate_accounts": len(family),
            "counted_accounts": len(users), "reaction_target_bundles": family,
            "overlapping_bundle_pairs": overlap_pairs, "account_bound": len(family),
            "typed_supply_bound": typed_bound, "size_only_capacity_bound": size_bound,
            "exact_endpoint": exact, "models": maxima, "worlds": worlds,
            "objective_histogram": dict(histograms["R"]),
            "packing_witness_candidate_indices": chosen,
            "attaining_complete_assignment": lifted,
            "raw_graph_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    if not __debug__:
        raise SystemExit("Do not disable assertion checks with -O/-OO.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root = args.package_root.resolve()
    if not root.is_dir():
        parser.error("--package-root must be an existing directory")
    out = args.out.resolve()
    if out.exists() and any(out.iterdir()):
        parser.error("--out must be absent or empty")
    if out == root or root in out.parents:
        parser.error("Keep output outside the reproduction package")
    (out / "graphs").mkdir(parents=True, exist_ok=True)
    raw_path = root / "science/code/injective_raw.py"
    compiler_path = root / "science/bundle_endpoints/build_tp.py"
    raw_module = load(raw_path, "overlap_raw_evaluator")
    compiler = load(compiler_path, "overlap_tp_compiler")
    rows = []
    for m in range(1, 5):
        subsets = [tuple(i for i in range(m) if mask & (1 << i)) for mask in range(1, 1 << m)]
        for n in range(1, min(3, len(subsets)) + 1):
            for family in combinations(subsets, n):
                rows.append(check_fixture(len(rows), m, family, out, raw_module, compiler))
    groups = defaultdict(list)
    for r in rows:
        groups[r["missing_comments"], r["candidate_accounts"]].append(r)
    strata = []
    for (m, n), members in sorted(groups.items()):
        strata.append({"missing_comments": m, "candidate_accounts": n, "fixtures": len(members),
                       "worlds": sum(r["worlds"] for r in members),
                       "account_slack_instances": sum(r["account_bound"] > r["exact_endpoint"] for r in members),
                       "typed_slack_instances": sum(r["typed_supply_bound"] > r["exact_endpoint"] for r in members),
                       "size_only_slack_instances": sum(r["size_only_capacity_bound"] > r["exact_endpoint"] for r in members)})
    result = {"status": "PASS", "scope": "artificial controlled graphs; not corpus results or a general proof",
              "fixture_family": "all sets of 1-3 distinct nonempty subsets of 1-4 Comment objects",
              "models": ["R", "T", "P"], "fixtures": len(rows),
              "complete_author_assignments": sum(r["worlds"] for r in rows),
              "model_assignment_replays": 3 * sum(r["worlds"] for r in rows),
              "compiler_fixture_checks": 2 * len(rows),
              "account_slack_instances": sum(r["account_bound"] > r["exact_endpoint"] for r in rows),
              "typed_slack_instances": sum(r["typed_supply_bound"] > r["exact_endpoint"] for r in rows),
              "size_only_slack_instances": sum(r["size_only_capacity_bound"] > r["exact_endpoint"] for r in rows),
              "maximum_typed_slack": max(r["typed_supply_bound"] - r["exact_endpoint"] for r in rows),
              "maximum_size_only_slack": max(r["size_only_capacity_bound"] - r["exact_endpoint"] for r in rows),
              "strata": strata, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "reused_sources": {str(p.relative_to(root)).replace(chr(92), "/"): hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in (raw_path, compiler_path)},
              "interpretation": "All R/T/P predicates agree here because all accounts are USERs and all Comments have a known Issue parent. The owner has DEV-REP permanently. A candidate is COM-only exactly when it receives every reaction target; different winners must use disjoint bundles. Size-only capacity drops incidence, not parent types.",
              "results": rows}
    write_json(out / "RESULTS.json", result)
    print(json.dumps({k: v for k, v in result.items() if k not in {"results", "strata"}}, indent=2))


if __name__ == "__main__":
    main()
