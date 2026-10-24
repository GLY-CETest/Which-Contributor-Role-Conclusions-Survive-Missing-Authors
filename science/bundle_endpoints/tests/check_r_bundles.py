#!/usr/bin/env python3
"""New standard-library-only exhaustive fixtures for the actual six R routes.

No corpus inputs or supplied code are used. The compact compiler is compared
against exhaustive local-subset evaluation, including inclusion minimality.
"""
from itertools import product, combinations
from collections import Counter
from pathlib import Path
import argparse
import json

EXT = "EXTERNAL"
ROLES = ("DEV", "REP", "MER", "REV", "COM", "CHE")
QUAL = {"Issue", "Pull", "Review"}
REACT = QUAL | {"Comment"}


def powerset(items):
    items = tuple(items)
    for k in range(len(items) + 1):
        for values in combinations(items, k):
            yield frozenset(values)


def direct(obj):
    return {"Issue": "REP", "Pull": "DEV", "Review": "REV",
            "Commit": "MER" if obj.get("merged", False) else "DEV"}.get(obj["kind"])


def parent(graph, obj):
    p = obj.get("parent")
    return p if p in graph["objects"] and graph["objects"][p]["kind"] in QUAL else None


def evaluate_local(graph, u, subset):
    """Canonical completed world: S to u, all other missing objects external."""
    objects = graph["objects"]
    authors = {o: (u if o in subset else EXT) if v["author"] is None else v["author"]
               for o, v in objects.items()}
    roles = set()
    for o, obj in objects.items():
        if authors[o] != u:
            continue
        supplied = direct(obj)
        if supplied:
            roles.add(supplied)
        elif obj["kind"] == "Comment":
            p = parent(graph, obj)
            if p is not None:
                roles.add(direct(objects[p]) if authors[p] == u else "COM")
    for actor, target in graph["reactions"]:
        if actor == u and objects[target]["kind"] in REACT and authors[target] != u:
            roles.add("CHE")
    return frozenset(roles)


def score(roles):
    return int(roles == {"COM"}) - int(roles == {"REP"})


def compile_minimal_bundles(graph, u):
    """Semantic formula, not a subset search or optimizer."""
    objects = graph["objects"]
    missing = {o for o, obj in objects.items() if obj["author"] is None}
    anchor = evaluate_local(graph, u, frozenset())
    if anchor == {"REP"}:
        good = set()
        for o in missing:
            obj = objects[o]
            role = direct(obj)
            if role is not None:
                if role != "REP":
                    good.add(o)
            elif obj["kind"] == "Comment":
                p = parent(graph, obj)
                if p is not None:
                    route = direct(objects[p]) if objects[p]["author"] == u else "COM"
                    if route != "REP":
                        good.add(o)
        return {frozenset([o]) for o in good}
    if anchor == {"COM"} or not anchor <= {"COM", "CHE"}:
        return set()

    required = set()
    for actor, target in graph["reactions"]:
        if actor != u or objects[target]["kind"] not in REACT:
            continue
        author = objects[target]["author"]
        if author is None:
            required.add(target)
        elif author != u:
            return set()  # Fixed other-author reaction is an indelible CHE witness.
    if any(objects[o]["kind"] != "Comment" for o in required):
        return set()
    productive, bad = set(), set()
    for o in missing:
        if objects[o]["kind"] != "Comment":
            continue
        p = parent(graph, objects[o])
        if p is None:
            continue  # Neutral Comment can clear a reaction but supplies no role.
        if objects[p]["author"] == u:
            bad.add(o)
        else:
            productive.add(o)
    if required & bad:
        return set()
    if "COM" in anchor or required & productive:
        assert required  # A new COM-only event cannot be an empty assignment.
        return {frozenset(required)}
    return {frozenset(required | {c}) for c in productive}


def baseline(mask):
    obj, reactions = {}, []
    for i, role in enumerate(ROLES):
        if not (mask >> i) & 1:
            continue
        if role in {"DEV", "REP", "MER", "REV"}:
            kind = {"DEV": "Commit", "REP": "Issue", "MER": "Commit", "REV": "Review"}[role]
            obj["base_" + role] = {"kind": kind, "author": "u", "merged": role == "MER"}
        else:
            obj["base_other_issue"] = {"kind": "Issue", "author": "v"}
            if role == "COM":
                obj["base_com"] = {"kind": "Comment", "author": "u", "parent": "base_other_issue"}
            else:
                obj["base_reaction"] = {"kind": "Comment", "author": "v", "parent": "base_other_issue"}
                reactions.append(("u", "base_reaction"))
    return {"accounts": ["u", "v"], "objects": obj, "reactions": reactions}


def fixtures():
    for mask in range(64):
        # All parent types, known-own/known-other/missing parent and comment
        # authors, and every reaction-presence pattern on parent and comment.
        for pkind in ("Issue", "Pull", "Review", "Commit", None):
            for pauthor in (("u", "v", None) if pkind else (None,)):
                for cauthor, rmask in product(("u", "v", None), range(4)):
                    g = baseline(mask)
                    if pkind:
                        g["objects"]["P"] = {"kind": pkind, "author": pauthor}
                    g["objects"]["C"] = {"kind": "Comment", "author": cauthor,
                                            "parent": "P" if pkind else None}
                    if pkind and rmask & 1:
                        g["reactions"].append(("u", "P"))
                    if rmask & 2:
                        g["reactions"].append(("u", "C"))
                    yield f"routes/{mask}/{pkind}/{pauthor}/{cauthor}/{rmask}", g
        # Both commit routing branches; reactions on Commit do not supply CHE.
        for merged, react in product((False, True), repeat=2):
            g = baseline(mask)
            g["objects"]["K"] = {"kind": "Commit", "author": None, "merged": merged}
            if react:
                g["reactions"].append(("u", "K"))
            yield f"commit/{mask}/{merged}/{react}", g
        # Multi-object bundles; existing comments on the variable parent;
        # neutral parentless comments; and multiple reaction witnesses.
        for pkind, pauthor, rmask, known_comment in product(
                ("Issue", "Pull", "Review", None), ("u", "v", None), range(8), (False, True)):
            if pkind is None and pauthor is not None:
                continue
            g = baseline(mask)
            if pkind:
                g["objects"]["P"] = {"kind": pkind, "author": pauthor}
            for c in ("C1", "C2"):
                g["objects"][c] = {"kind": "Comment", "author": None,
                                     "parent": "P" if pkind else None}
            # An independent productive Comment can supplement neutral targets.
            g["objects"]["other_parent"] = {"kind": "Issue", "author": "v"}
            g["objects"]["C3"] = {"kind": "Comment", "author": None, "parent": "other_parent"}
            if known_comment:
                g["objects"]["known_C"] = {"kind": "Comment", "author": "u",
                                              "parent": "P" if pkind else None}
            for bit, target in enumerate(("C1", "C2", "C3")):
                if rmask >> bit & 1:
                    g["reactions"].append(("u", target))
            yield f"bundles/{mask}/{pkind}/{pauthor}/{rmask}/{known_comment}", g


def check(name, graph):
    missing = tuple(o for o, obj in graph["objects"].items() if obj["author"] is None)
    anchor = evaluate_local(graph, "u", frozenset())
    positive = set()
    local_evaluations = 0
    for subset in powerset(missing):
        delta = score(evaluate_local(graph, "u", subset)) - score(anchor)
        assert delta <= 1, (name, subset, "unexpected two-unit positive gain")
        local_evaluations += 1
        if delta > 0:
            assert delta == 1
            positive.add(subset)
    minimal = {s for s in positive if not any(t < s for t in positive)}
    compiled = compile_minimal_bundles(graph, "u")
    assert minimal == compiled, (name, graph, minimal, compiled)
    assert all(any(b <= s for b in compiled) for s in positive)
    return {"local_evaluations": local_evaluations, "positive_sets": len(positive),
            "minimal_bundles": len(compiled), "has_multi_bundle": any(len(b)>1 for b in compiled),
            "anchor": "-".join(sorted(anchor)) or "EMPTY"}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Optimized mode is unsupported for assertion-based scientific fixtures.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("--out must be absent or empty")
    args.out.mkdir(parents=True,exist_ok=True)
    totals = Counter()
    anchors = Counter()
    first_multi = None
    for name, graph in fixtures():
        result = check(name, graph)
        totals["fixtures"] += 1
        for key in ("local_evaluations", "positive_sets", "minimal_bundles"):
            totals[key] += result[key]
        totals["fixtures_with_multi_object_bundles"] += result["has_multi_bundle"]
        anchors[result["anchor"]] += 1
        if first_multi is None and result["has_multi_bundle"]:
            first_multi = {"name": name, "graph": graph,
                           "bundles": [sorted(s) for s in compile_minimal_bundles(graph, "u")]}
    # Explicitly retain nonmonotonicity: a positive singleton need not stay
    # positive when its missing Issue parent is assigned to the same account.
    g = baseline(1 << ROLES.index("REP"))
    g["objects"].update({"I": {"kind": "Issue", "author": None},
                          "C": {"kind": "Comment", "author": None, "parent": "I"}})
    assert score(evaluate_local(g, "u", {"C"})) - score(evaluate_local(g, "u", set())) == 1
    assert score(evaluate_local(g, "u", {"I", "C"})) - score(evaluate_local(g, "u", set())) == 0
    output = {"scope": "New deterministic fixtures only; no corpus optimization",
              "totals": dict(totals), "anchor_coverage": dict(anchors),
              "first_multi_object_example": first_multi,
              "nonmonotone_superset_example": g,
              "status": "all assertions passed"}
    path = args.out/"compact_R_bundle_check_results.json"
    path.write_text(json.dumps(output, indent=2)+"\n")
    print(json.dumps({"totals": dict(totals), "anchor_configurations": len(anchors),
                      "status": output["status"]}, indent=2))
