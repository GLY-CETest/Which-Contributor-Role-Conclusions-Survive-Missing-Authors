#!/usr/bin/env python3
"""Independent data-only slice checker. No evaluator, bounds, masks or solver.

Reads frozen local inputs; imports only stdlib; never imports the research package.
It intentionally has no method-execution entry point. All writes go to a new out.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import resource
import sys
import time
import zlib

ELIGIBLE = {"ISSUE", "PULL", "REVIEW", "COMMIT", "COMMENT"}
QUALIFYING = {"ISSUE", "PULL", "REVIEW"}
RELS = {"AUTHORS", "HAS_PARENT", "MERGED_AS", "REACTS"}
PREFIX = ["sourcecred", "github"]


class ContractError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ContractError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_bound(workspace, pin):
    path = (workspace / pin["path"]).resolve(strict=True)
    require(workspace in path.parents, "Input outside workspace")
    raw = path.read_bytes()
    require(sha(raw) == pin["sha256"], "Input hash drift: " + pin["path"])
    if "bytes" in pin:
        require(len(raw) == pin["bytes"], "Input length drift: " + pin["path"])
    return raw


def decompress_bounded(raw, compressed_limit, inflated_limit):
    require(len(raw) <= compressed_limit, "Compressed input limit")
    dec = zlib.decompressobj()
    out = dec.decompress(raw, inflated_limit + 1)
    require(len(out) <= inflated_limit and not dec.unconsumed_tail,
            "Inflated input limit")
    require(dec.eof and not dec.unused_data, "Invalid/trailing zlib stream")
    return out


def is_account(address):
    return (len(address) >= 4 and address[:3] == PREFIX + ["USERLIKE"]
            and address[3] in {"USER", "BOT"})


def parse_and_own(raw):
    wrapper = json.loads(raw)
    require(isinstance(wrapper, list) and len(wrapper) == 2, "Graph wrapper")
    graph = wrapper[1]["graphJSON"][1]
    addresses = graph["sortedNodeAddresses"]
    require(all(isinstance(a, list) and len(a) >= 3
                and all(isinstance(x, str) for x in a) for a in addresses),
            "Malformed native address")
    require(len(set(map(tuple, addresses))) == len(addresses), "Duplicate address")
    nodes = {n["index"]: n for n in graph["nodes"]}
    require(len(nodes) == len(graph["nodes"]), "Duplicate present node index")
    require(all(type(i) is int and 0 <= i < len(addresses) for i in nodes),
            "Invalid present node index")
    repos = {}
    for i in nodes:
        a = addresses[i]
        if a[:3] == PREFIX + ["REPO"]:
            require(len(a) == 5, "Noncanonical REPO address")
            key = "/".join(a[3:5]).casefold()
            require(key not in repos, "Casefold REPO collision")
            repos[key] = i
    owners = {i: key for key, i in repos.items()}
    unmapped = []
    for i, n in nodes.items():
        a = addresses[i]
        if a[:2] != PREFIX or a[2] not in ELIGIBLE:
            continue
        if a[2] == "COMMIT":
            matches = {m.casefold() for m in re.findall(
                r"https://github\.com/([^/\s)]+/[^/\s)]+)/commit/",
                n.get("description", ""))}
            key = next(iter(matches)) if len(matches) == 1 else None
        elif a[2] == "COMMENT":
            require(len(a) >= 6, "Truncated Comment address")
            key = "/".join(a[4:6]).casefold()
        else:
            require(len(a) >= 5, "Truncated object address")
            key = "/".join(a[3:5]).casefold()
        if key in repos:
            owners[i] = key
        else:
            unmapped.append(i)
    for e in graph["edges"]:
        require(all(type(e[k]) is int and 0 <= e[k] < len(addresses)
                    for k in ("srcIndex", "dstIndex")), "Invalid edge reference")
        require(isinstance(e["address"], list) and len(e["address"]) >= 3,
                "Invalid edge address")
    return graph, addresses, nodes, repos, owners, unmapped


def check_slice(graph, addresses, nodes, owners, repo_key, manifest, admission,
                protocol_sha, source_pin, unmapped):
    present = set(nodes)
    primary = {i for i, owner in owners.items() if owner == repo_key}
    eligible = {i for i in primary if addresses[i][2] in ELIGIBLE}
    accounts, role_edges, invalid, cross = set(), [], [], []
    authors, parents = defaultdict(set), defaultdict(set)
    nonrole_boundary = []
    reaction_pairs = Counter()
    for ei, e in enumerate(graph["edges"]):
        s, t, rel = e["srcIndex"], e["dstIndex"], e["address"][2]
        if s not in primary and t not in primary:
            continue
        valid = s in present and t in present
        if valid:
            for index in (s, t):
                a = addresses[index]
                if a[:3] == PREFIX + ["USERLIKE"]:
                    require(is_account(a), "Unknown incident USERLIKE subtype")
                    accounts.add(index)
        if rel not in RELS:
            if (not (s in primary and t in primary)
                    and addresses[s][:3] != PREFIX + ["USERLIKE"]
                    and addresses[t][:3] != PREFIX + ["USERLIKE"]):
                nonrole_boundary.append(ei)
            continue
        if not valid:
            invalid.append(ei)
            continue
        if rel in {"HAS_PARENT", "MERGED_AS"}:
            if owners.get(s) != repo_key or owners.get(t) != repo_key:
                cross.append(ei)
                continue
        elif owners.get(t) != repo_key or not is_account(addresses[s]):
            invalid.append(ei)
            continue
        if rel == "AUTHORS":
            require(addresses[t][2] in ELIGIBLE, "Unexpected AUTHORS target type")
            authors[t].add(s)
        elif rel == "MERGED_AS":
            require(addresses[s][2] == "PULL" and addresses[t][2] == "COMMIT",
                    "Unexpected MERGED_AS endpoint types")
        elif rel == "REACTS":
            require(addresses[t][2] in QUALIFYING | {"COMMENT"},
                    "Unexpected REACTS target type")
            reaction_pairs[s, t] += 1
        elif addresses[s][2] == "COMMENT" and addresses[t][2] in QUALIFYING:
            parents[s].add(t)
        role_edges.append(ei)

    natural = {i for i in eligible if not authors[i]}
    multi = {i for i in eligible if len(authors[i]) > 1}
    multiple_parent = {i for i in eligible if len(parents[i]) > 1}
    checks = {
        "unit": admission["unit"],
        "source_sha256": source_pin["sha256"],
        "protocol_sha256": protocol_sha,
        "primary_node_indices": sorted(primary),
        "account_node_indices_before_masking": sorted(accounts),
        "U_R_indices": sorted(accounts),
        "U_TP_indices": sorted(i for i in accounts if addresses[i][3] == "USER"),
        "role_edge_indices": role_edges,
        "qualifying_dependency_closure_complete": not invalid and not cross and not unmapped,
        "nonrole_boundary_edge_indices": nonrole_boundary,
    }
    for field, expected in checks.items():
        require(manifest[field] == expected, admission["unit"] + ": manifest " + field)
    require(manifest["eligibility"] == admission, "Embedded admission mismatch")
    require(manifest["source_file"] == source_pin["path"], "Manifest source path")
    counters = {
        "eligible_objects": len(eligible), "natural_authorless_slots": len(natural),
        "object_counts_by_type": {t: sum(addresses[i][2] == t for i in eligible)
                                  for t in sorted(ELIGIBLE)},
        "authorless_by_type": {t: sum(addresses[i][2] == t for i in natural)
                              for t in sorted(ELIGIBLE)},
        "counted_R_accounts": len(accounts),
        "counted_TP_USER_accounts": sum(addresses[i][3] == "USER" for i in accounts),
        "fixed_BOT_nodes": sum(addresses[i][3] == "BOT" for i in accounts),
        "known_multi_author_objects": len(multi),
        "multiple_qualifying_parents": len(multiple_parent),
        "invalid_role_edges": len(invalid), "cross_repo_role_dependencies": len(cross),
        "nonrole_boundary_edges": len(nonrole_boundary),
        "instance_unmapped_eligible_objects": len(unmapped),
        "zero_natural_missing": not natural, "no_eligible_objects": not eligible,
        "empty_repo_slice": not eligible and not accounts,
    }
    for field, expected in counters.items():
        require(admission[field] == expected, admission["unit"] + ": admission " + field)
    expected_pass = not (multi or multiple_parent or invalid or cross or unmapped)
    require((admission["exact_input_gate"] == "INPUT_PRECONDITIONS_PASS") == expected_pass,
            "Single-author input gate mismatch")
    orphan_comments = [i for i in natural if addresses[i][2] == "COMMENT" and not parents[i]]
    return {
        "unit": admission["unit"], "data_only_checks": "PASS", **counters,
        "missing_comments_without_qualifying_parent": len(orphan_comments),
        "parallel_reaction_edges_beyond_first_actor_target":
            sum(n - 1 for n in reaction_pairs.values()),
        "all_original_role_edge_indices_retained": True,
        "method_status": "NOT_RUN_APPROVAL_REQUIRED",
        "single_author_input_gate": admission["exact_input_gate"],
    }, eligible


