"""Independent edge-centric raw checker/oracle. Does not import method/adapter code.

Rebuilds repository ownership and incident-account U directly from original raw
bytes plus the frozen manifest, rejecting a different projection. Roles are sets
of names, not the production bitmask implementation. No output writes or CLI.
"""
from collections import defaultdict
import hashlib
import itertools
import json
import re
import time
import zlib


def check(test, detail):
    if not test:
        raise ValueError(detail)


class RawSlice:
    def __init__(self, source_bytes, manifest):
        check(hashlib.sha256(source_bytes).hexdigest() == manifest["source_sha256"], "Raw source hash mismatch")
        self.raw = json.loads(zlib.decompress(source_bytes))[1]["graphJSON"][1]
        self.address = self.raw["sortedNodeAddresses"]
        node_list = self.raw["nodes"]
        self.nodes = {n["index"]: n for n in node_list}
        check(len(self.nodes) == len(node_list), "Duplicate nodes")
        check(len(set(map(tuple, self.address))) == len(self.address), "Duplicate addresses")
        repos = {i: "/".join(self.address[i][3:5]).casefold() for i in self.nodes
                 if self.address[i][:3] == ["sourcecred", "github", "REPO"]}
        check(len(set(repos.values())) == len(repos), "Ambiguous repository identity")
        native_repo = manifest["unit"].split("::", 1)[1]
        target = native_repo.casefold()
        check(target in repos.values(), "Repository not present")
        owner = dict(repos)
        for i, node in self.nodes.items():
            a = self.address[i]
            if a[:2] != ["sourcecred", "github"] or a[2] not in {"ISSUE", "PULL", "REVIEW", "COMMENT", "COMMIT"}:
                continue
            if a[2] == "COMMIT":
                matches = set(s.casefold() for s in re.findall(r"https://github\.com/([^/\s)]+/[^/\s)]+)/commit/", node.get("description", "")))
                check(len(matches) == 1, "Commit lacks unique repository")
                name = next(iter(matches))
            elif a[2] == "COMMENT":
                name = "/".join(a[4:6]).casefold()
            else:
                name = "/".join(a[3:5]).casefold()
            check(name in repos.values(), "Unowned activity object")
            owner[i] = name
        core = {i for i, name in owner.items() if name == target}
        check(sorted(core) == manifest["primary_node_indices"], "Raw independent object partition mismatch")
        accounts = set()
        valid_edges = []
        role_indices = []
        for ei, e in enumerate(self.raw["edges"]):
            s, t, rel = e["srcIndex"], e["dstIndex"], e["address"][2]
            if s not in core and t not in core:
                continue
            if s not in self.nodes or t not in self.nodes:
                check(rel not in {"AUTHORS", "HAS_PARENT", "REACTS", "MERGED_AS"}, "Invalid raw role endpoint")
                continue
            for i in (s, t):
                a = self.address[i]
                if a[:3] == ["sourcecred", "github", "USERLIKE"]:
                    check(a[3] in {"USER", "BOT"}, "Unknown account type")
                    accounts.add(i)
            if rel in {"AUTHORS", "REACTS"}:
                check(t in core and self.address[s][:3] == ["sourcecred", "github", "USERLIKE"], "Raw edge direction/type")
            elif rel in {"HAS_PARENT", "MERGED_AS"}:
                check(s in core and t in core, "Raw boundary dependency")
            if rel in {"AUTHORS", "HAS_PARENT", "REACTS", "MERGED_AS"}:
                role_indices.append(ei)
                valid_edges.append((s, t, rel))
        check(sorted(accounts) == manifest["U_R_indices"] == manifest["account_node_indices_before_masking"], "Raw independent incident U mismatch")
        humans = {i for i in accounts if self.address[i][3] == "USER"}
        check(sorted(humans) == manifest["U_TP_indices"], "Raw independent USER U mismatch")
        check(role_indices == manifest["role_edge_indices"], "Raw independent role-edge projection mismatch")
        self.accounts, self.humans = accounts, humans
        self.kind = {i: self.address[i][2] for i in core}
        self.objects = {i for i in core if self.kind[i] in {"ISSUE", "PULL", "REVIEW", "COMMENT", "COMMIT"}}
        self.edges = tuple(valid_edges)
        self.authors = {i: set() for i in self.objects}
        self.parent = defaultdict(set)
        self.merge_targets = set()
        for s, t, rel in self.edges:
            if rel == "AUTHORS":
                check(t in self.objects and s in self.accounts, "Raw author outside typed object/domain")
                self.authors[t].add(s)
            elif rel == "HAS_PARENT" and self.kind[s] == "COMMENT" and self.kind[t] in {"ISSUE", "PULL", "REVIEW"}:
                self.parent[s].add(t)
            elif rel == "MERGED_AS":
                check(self.kind[s] == "PULL" and self.kind[t] == "COMMIT", "Raw wrong merge types")
                self.merge_targets.add(t)
        self.missing = tuple(sorted(o for o in self.objects if not self.authors[o]))

    def population(self, model):
        check(model in {"R", "T", "P"}, "Unknown model")
        return self.accounts if model == "R" else self.humans

    def evaluate(self, model, assignment):
        pop = self.population(model)
        check(set(assignment) == set(self.missing), "Raw checker requires every missing slot")
        check(all(type(u) is int and (u == -1 or u in pop) for u in assignment.values()), "Raw recipient outside declared domain")
        authors = {o: {assignment[o]} if o in assignment else set(a) for o, a in self.authors.items()}
        out = {u: set() for u in pop}
        for u, o, relation in itertools.chain(self.edges, ((u, o, "AUTHORS") for o, u in assignment.items())):
            if u not in out:
                continue
            if relation == "AUTHORS":
                typ = self.kind[o]
                if typ == "ISSUE": out[u].add("REP")
                elif typ == "PULL": out[u].add("DEV")
                elif typ == "REVIEW": out[u].add("REV")
                elif typ == "COMMIT": out[u].add("MER" if o in self.merge_targets else "DEV")
                elif typ == "COMMENT":
                    for p in self.parent[o]:
                        if u in authors[p]:
                            out[u].add({"ISSUE": "REP", "PULL": "DEV", "REVIEW": "REV"}[self.kind[p]])
                        elif model == "R" or len(authors[p]) > 0:
                            if model == "R" or self.kind[p] == "ISSUE": out[u].add("COM")
                            elif model == "P" and self.kind[p] == "PULL": out[u].add("REV")
            elif relation == "REACTS" and self.kind[o] in {"ISSUE", "PULL", "REVIEW", "COMMENT"}:
                if u not in authors[o] and (model == "R" or len(authors[o]) > 0): out[u].add("CHE")
        return out


def scores(profiles):
    single = sum(len(r) == 1 for r in profiles.values())
    multiple = sum(len(r) > 1 for r in profiles.values())
    che = sum(r == {"CHE"} for r in profiles.values())
    rep = sum(r == {"REP"} for r in profiles.values())
    com = sum(r == {"COM"} for r in profiles.values())
    return {"strict_single_role_majority": single - multiple,
            "CHE_only_gt_REP_only": rep - che,
            "REP_only_gt_COM_only": com - rep}


def domain_size(population_size, missing_count, limit=200000):
    check(population_size >= 0 and missing_count >= 0 and limit >= 1, "Bad finite-domain size")
    value = 1
    factor = population_size + 1
    for _ in range(missing_count):
        if value > limit // factor:
            return None
        value *= factor
    return value


def enumerate_oracle(raw, model, seconds=60, limit=200000, observe=None):
    """One complete traversal shared by all queries, or explicit partial timeout.

    Optional observe validates production roles/bounds for each independently
    reconstructed raw result; it is never used to produce the raw score.
    """
    pop = raw.population(model)
    size = domain_size(len(pop), len(raw.missing), limit)
    if size is None:
        return {"status": "not_applicable_domain_limit", "exact": False,
                "assignment_limit": limit, "assignments_checked": 0}
    start = time.monotonic()
    extrema = {}
    count = 0
    for values in itertools.product([-1] + sorted(pop), repeat=len(raw.missing)):
        if time.monotonic() - start >= seconds:
            return {"status": "timeout", "exact": False, "domain_size": size,
                    "assignments_checked": count, "observed_extrema": extrema}
        assignment = dict(zip(raw.missing, values))
        profile = raw.evaluate(model, assignment)
        result = scores(profile)
        if observe is not None:
            observe(assignment, profile, result)
        for query, value in result.items():
            if query not in extrema:
                extrema[query] = {"min": value, "max": value,
                                  "min_assignment": dict(assignment), "max_assignment": dict(assignment)}
            else:
                if value < extrema[query]["min"]:
                    extrema[query].update(min=value, min_assignment=dict(assignment))
                if value > extrema[query]["max"]:
                    extrema[query].update(max=value, max_assignment=dict(assignment))
        count += 1
    if time.monotonic() - start > seconds:
        return {"status": "timeout", "exact": False, "domain_size": size,
                "assignments_checked": count, "observed_extrema": extrema,
                "note": "Traversal finished after the oracle phase deadline; not accepted as an in-budget exact result."}
    return {"status": "complete", "exact": True, "domain_size": size,
            "assignments_checked": count, "extrema": extrema,
            "seconds": time.monotonic() - start}
