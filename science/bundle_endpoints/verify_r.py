#!/usr/bin/env python3
"""Independently verify R input identities, singleton edges, certificates and full role replay."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json

import argparse
import sys
from pathlib import PurePosixPath

SCHEMA_VERSION = "bundle-endpoints-v1"
HERE = Path(__file__).resolve().parent
OUT = CERT_DIR = PACKAGE_ROOT = None
GRAPH_PINS = {}


def configure():
    """Explicit input/output boundary; scientific parsers remain independent."""
    global OUT, CERT_DIR, PACKAGE_ROOT, INPUT_ROOT, ROOT, BASE, RAW, PIN_PATH, PINS, GRAPH_PINS
    if not __debug__:
        raise SystemExit("ERROR: optimized Python mode disables required checks; omit -O/-OO.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    if Path(__file__).name.startswith("verify_"):
        parser.add_argument("--cert-dir", required=True, type=Path)
    args = parser.parse_args()
    PACKAGE_ROOT = args.package_root.resolve(strict=True)
    OUT = args.out.resolve()
    if OUT == PACKAGE_ROOT or PACKAGE_ROOT in OUT.parents:
        parser.error("--out must be a dedicated directory outside the input package")
    if OUT.exists() and (not OUT.is_dir() or any(OUT.iterdir())):
        parser.error("--out must be absent or empty; existing results are never overwritten")
    CERT_DIR = args.cert_dir.resolve(strict=True) if hasattr(args, "cert_dir") else None
    if CERT_DIR is not None and (OUT == CERT_DIR or OUT in CERT_DIR.parents or CERT_DIR in OUT.parents):
        parser.error("--out must not overlap the read-only --cert-dir")
    PIN_PATH = PINS = PACKAGE_ROOT / "EXPECTED_SCIENTIFIC_INPUTS.json"
    all_pins = json.loads(PIN_PATH.read_text(encoding="utf-8"))["files"]
    graphs = {}
    for rel, pin in sorted(all_pins.items()):
        if not rel.startswith("science/inputs/graphs/") or not rel.endswith(".json"):
            continue
        pure = PurePosixPath(rel)
        if pure.is_absolute() or ".." in pure.parts or str(pure) != rel or chr(92) in rel:
            raise ValueError("Invalid relative graph path in input pins: " + rel)
        path = (PACKAGE_ROOT / rel).resolve(strict=True)
        if PACKAGE_ROOT not in path.parents:
            raise ValueError("Pinned graph escapes package root: " + rel)
        raw = path.read_bytes()
        if len(raw) != pin["bytes"] or hashlib.sha256(raw).hexdigest() != pin["sha256"]:
            raise ValueError("Pinned input length/hash mismatch: " + rel)
        graphs[rel] = pin
    if len(graphs) != 100 or len({Path(r).name for r in graphs}) != 100:
        raise ValueError("This fixed-corpus endpoint requires exactly 100 unambiguous pinned graphs")
    GRAPH_PINS = {Path(rel).name: {"input_path": rel, "input_sha256": pin["sha256"], "input_bytes": pin["bytes"]}
                  for rel, pin in graphs.items()}
    INPUT_ROOT = ROOT = BASE = RAW = PACKAGE_ROOT
    OUT.mkdir(parents=True, exist_ok=True)
    identity = {"schema_version": SCHEMA_VERSION, "program": Path(__file__).name,
                "program_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "input_manifest_sha256": hashlib.sha256(PIN_PATH.read_bytes()).hexdigest(),
                "graph_count": len(graphs), "python_version": list(sys.version_info[:3]),
                "dependencies": "Python standard library only", "network_required": False}
    (OUT / "RUN_IDENTITY.json").write_text(json.dumps(identity, indent=2, sort_keys=True)+"\n", encoding="utf-8")


def with_input_identity(value):
    if isinstance(value, list):
        return [with_input_identity(v) for v in value]
    if isinstance(value, dict):
        result = {k: with_input_identity(v) for k, v in value.items()}
        if result.get("file") in GRAPH_PINS:
            identity = GRAPH_PINS[result["file"]]
            for k,v in identity.items():
                if k in result and result[k] != v:
                    raise ValueError("Conflicting input identity for " + result["file"])
            result.update(identity)
        return result
    return value


def require_input_identity(value, rel, pin):
    if value.get("input_path") != rel or value.get("input_sha256") != pin["sha256"] or value.get("input_bytes") != pin["bytes"]:
        raise ValueError("Certificate input identity mismatch: " + rel)


NAMES=("REP","COM","CHE","DEV","REV","MER")  # Deliberately not builder bit order.
EXT=-1
PARENT_TYPES={"ISSUE","PULL","REVIEW"}
OBJECT_TYPES=PARENT_TYPES|{"COMMIT","COMMENT"}


def write(name,value):
    (OUT/name).write_text(json.dumps(with_input_identity(value),indent=2,ensure_ascii=False,sort_keys=True)+"\n",encoding="utf-8")


def load_raw(path,pin):
    blob=path.read_bytes()
    assert len(blob)==pin["bytes"] and hashlib.sha256(blob).hexdigest()==pin["sha256"]
    body=json.loads(blob)[1]["graphJSON"][1]
    addresses=body["sortedNodeAddresses"]
    ids={node["index"] for node in body["nodes"]}
    users={i for i in ids if addresses[i][:3]==["sourcecred","github","USERLIKE"]
           and addresses[i][3] in {"USER","BOT"}}
    types={i:addresses[i][2] for i in ids if addresses[i][:2]==["sourcecred","github"]
           and addresses[i][2] in OBJECT_TYPES}
    known=defaultdict(set); raw_author_targets=set(); parent_edges=defaultdict(set)
    is_merged=set(); reacts=defaultdict(set)
    for edge in body["edges"]:
        tag=edge["address"][2]; a=edge["srcIndex"]; b=edge["dstIndex"]
        if tag=="AUTHORS" and b in types:
            raw_author_targets.add(b)
            if a in users: known[b].add(a)
        if a not in ids or b not in ids: continue
        if tag=="HAS_PARENT" and types.get(a)=="COMMENT" and types.get(b) in PARENT_TYPES:
            parent_edges[a].add(b)
        if tag=="MERGED_AS" and types.get(a)=="PULL" and types.get(b)=="COMMIT":
            is_merged.add(b)
        if tag=="REACTS" and a in users and types.get(b) in PARENT_TYPES|{"COMMENT"}:
            reacts[a].add(b)
    assert all(len(known[x])==1 for x in raw_author_targets)
    assert all(len(ps)<=1 for ps in parent_edges.values())
    unknown=set(types)-raw_author_targets
    parents={c:next(iter(ps)) for c,ps in parent_edges.items() if ps}
    comments={x for x in unknown if types[x]=="COMMENT"}
    assert comments<=parents.keys()
    author0={x:set(known[x]) if x in raw_author_targets else {EXT} for x in types}
    return addresses,users,types,unknown,comments,parents,is_merged,dict(reacts),author0


def direct_index(kind,merged):
    if kind=="ISSUE": return 0
    if kind=="PULL": return 3
    if kind=="REVIEW": return 4
    if kind=="COMMIT": return 5 if merged else 3
    return None


def replay(users,types,parents,merged,reacts,authors):
    """Account-centric full R evaluation; independent of candidate compilation."""
    owned={u:[] for u in users}
    for obj,people in authors.items():
        for u in people:
            if u in owned: owned[u].append(obj)
    profiles={}
    for u in users:
        result=set()
        for obj in owned[u]:
            role=direct_index(types[obj],obj in merged)
            if role is not None:
                result.add(NAMES[role])
            elif obj in parents:
                p=parents[obj]
                result.add(NAMES[direct_index(types[p],False)] if u in authors[p] else "COM")
        if any(u not in authors[target] for target in reacts.get(u,set())):
            result.add("CHE")
        profiles[u]=frozenset(result)
    return profiles,owned


def contribution(roles):
    return int(roles=={"COM"})-int(roles=={"REP"})


def witness_tables(users,types,unknown,parents,merged,reacts,authors,owned):
    counters={u:[0]*6 for u in users}
    comments_by_parent=defaultdict(Counter)
    missing_reactions={u:set() for u in users}
    fixed_other_reactions={u:set() for u in users}
    for u in users:
        for obj in owned[u]:
            role=direct_index(types[obj],obj in merged)
            if role is not None:
                counters[u][role]+=1
            elif obj in parents:
                p=parents[obj]
                route=direct_index(types[p],False) if u in authors[p] else 1
                counters[u][route]+=1
                if p in unknown: comments_by_parent[p][u]+=1
        for target in reacts.get(u,set()):
            if u not in authors[target]:
                counters[u][2]+=1
                (missing_reactions[u] if target in unknown else fixed_other_reactions[u]).add(target)
    return counters,comments_by_parent,missing_reactions,fixed_other_reactions


def independent_envelope(u,types,unknown,comments,parents,merged,reacts,authors,owned):
    low=set(); high=set()
    for obj in owned[u]:
        d=direct_index(types[obj],obj in merged)
        if d is not None:
            low.add(NAMES[d])
        elif obj in parents:
            p=parents[obj]
            if p in unknown:
                high.update(("COM",NAMES[direct_index(types[p],False)]))
            else:
                low.add(NAMES[direct_index(types[p],False)] if u in authors[p] else "COM")
    for obj in unknown:
        d=direct_index(types[obj],obj in merged)
        if d is not None: high.add(NAMES[d])
    for c in comments:
        p=parents[c]
        if p in unknown:
            high.update(("COM",NAMES[direct_index(types[p],False)]))
        else:
            high.add(NAMES[direct_index(types[p],False)] if u in authors[p] else "COM")
    for target in reacts.get(u,set()):
        if target in unknown:
            high.add("CHE")
        elif u not in authors[target]:
            low.add("CHE")
    high|=low
    return low,high


def main():
    configure()
    certs={x["file"]:x for x in json.loads((CERT_DIR/"matching_vertex_cover_certificates.json").read_text())}
    assignments={x["file"]:x for x in json.loads((CERT_DIR/"complete_author_assignments.json").read_text())}
    comparison={x["file"]:x for x in json.loads((CERT_DIR/"per_graph_comparison.json").read_text())}
    pins=json.loads(PINS.read_text())["files"]
    checks=[]; profile_rows=[]; totals=Counter(); anchor_hist=Counter(); attained_hist=Counter()
    eligible_reactor_bundles=0
    for rel,pin in sorted(pins.items()):
        if not rel.startswith("science/inputs/graphs/") or not rel.endswith(".json"): continue
        file=Path(rel).name
        addresses,users,types,unknown,comments,parents,merged,reacts,author0=load_raw(RAW/rel,pin)
        cert=certs[file]; assignment=assignments[file]; row=comparison[file]
        for item in (cert, assignment, row): require_input_identity(item, rel, pin)
        assert cert["input_sha256"]==assignment["input_sha256"]==pin["sha256"]
        anchor,owned=replay(users,types,parents,merged,reacts,author0)
        counts,parent_count,react_unknown,react_fixed=witness_tables(users,types,unknown,parents,merged,reacts,author0,owned)
        for u in users:
            assert frozenset(NAMES[i] for i,n in enumerate(counts[u]) if n)==anchor[u]
            if anchor[u] in ({"CHE"},{"COM","CHE"}) and not react_fixed[u] and react_unknown[u]<=comments:
                assert len(react_unknown[u])==1, "Non-singleton positive bundle invalidates exact matching claim"
                eligible_reactor_bundles+=1
        # Check the full legal assignment, including every external object.
        entries=assignment["assignments"]
        assert len(entries)==len(unknown)
        assert {e["object_index"] for e in entries}==unknown
        authors={o:set(ps) for o,ps in author0.items()}
        internal={}
        for e in entries:
            obj=e["object_index"]; who=e["author_index"]
            assert e["object_address"]==addresses[obj]
            assert who is None or who in users
            assert e["author_address"]==("EXTERNAL" if who is None else addresses[who])
            authors[obj]={EXT if who is None else who}
            if who is not None: internal[obj]=who
        assert all(authors[o]==author0[o] for o in types if o not in unknown)
        matched={e["object_index"]:e["account_index"] for e in cert["matching"]}
        assert len(matched)==len(cert["matching"])
        assert len(set(matched.values()))==len(matched)
        assert matched==internal and set(matched)<=unknown and set(matched.values())<=users
        cover_l=set(cert["vertex_cover"]["object_indices"])
        cover_r=set(cert["vertex_cover"]["account_indices"])
        assert len(cover_l)==len(cert["vertex_cover"]["object_indices"])
        assert len(cover_r)==len(cert["vertex_cover"]["account_indices"])
        assert cover_l<=unknown and cover_r<=users
        assert len(cover_l)+len(cover_r)==len(matched)==cert["matching_size"]==cert["cover_size"]

        # Regenerate *all* positive singleton edges by exact witness updates.
        # This does not use the account-class/suitable-object bundle compiler.
        digest=hashlib.sha256(); edge_count=0; matched_edges_seen=0; singleton_checks=0
        base_score={u:contribution(anchor[u]) for u in users}
        for obj in sorted(unknown):
            direct=direct_index(types[obj],obj in merged)
            for u in sorted(users):
                cs=counts[u].copy()
                if direct is not None:
                    cs[direct]+=1
                elif obj in parents:
                    p=parents[obj]
                    cs[direct_index(types[p],False) if u in author0[p] else 1]+=1
                n=parent_count.get(obj,{}).get(u,0)
                if n:
                    assert types[obj] in PARENT_TYPES
                    cs[1]-=n
                    cs[direct_index(types[obj],False)]+=n
                if obj in react_unknown[u]: cs[2]-=1
                assert min(cs)>=0
                mask=sum(1<<i for i,n in enumerate(cs) if n)
                delta=int(mask==2)-int(mask==1)-base_score[u]
                assert delta<=1
                singleton_checks+=1
                if delta==1:
                    edge_count+=1; digest.update(f"{obj},{u}\n".encode())
                    assert obj in cover_l or u in cover_r
                    if matched.get(obj)==u: matched_edges_seen+=1
        assert edge_count==cert["candidate_edges"]==row["candidate_edges"]
        assert digest.hexdigest()==cert["canonical_edge_sha256"]
        assert matched_edges_seen==len(matched)

        attained,_=replay(users,types,parents,merged,reacts,authors)
        recipients=set(matched.values())
        for u in users:
            if u in recipients:
                assert contribution(attained[u])-contribution(anchor[u])==1
            else:
                assert attained[u]==anchor[u]
        r=sum(rs=={"REP"} for rs in anchor.values())
        b=sum(rs=={"COM"} for rs in anchor.values())
        f=0; p=0
        for u in users:
            low,high=independent_envelope(u,types,unknown,comments,parents,merged,reacts,author0,owned)
            assert low<=anchor[u]<=high
            f+=low==high=={"REP"}
            p+=low<={"COM"}<=high
        c=len(comments); t=sum(types[o] in {"COMMIT","PULL","REVIEW"} for o in unknown)
        m=len(unknown); base=b-r
        envelope=base+min(m,r-f+p-b)
        noissue=base+min(t+c,r-f+p-b)
        typed=base+min(t+c,r-f+min(c,p-b))
        exact=sum(contribution(rs) for rs in attained.values())
        independent={"r":r,"b":b,"f":f,"p":p,"c":c,"t":t,"m":m,
                     "anchor_difference":base,"envelope_upper":envelope,"no_issue_upper":noissue,
                     "typed_upper":typed,"matching_size":len(matched),"exact_upper_claim":exact,
                     "typed_slack":typed-exact,"candidate_edges":edge_count}
        assert all(row[k]==v for k,v in independent.items())
        assert exact==base+len(matched)<=typed
        checks.append({"file":file,"all_checks_passed":True,**independent,
                       "singleton_witness_evaluations":singleton_checks,
                       "attained_REP":sum(rs=={"REP"} for rs in attained.values()),
                       "attained_COM":sum(rs=={"COM"} for rs in attained.values())})
        profile_rows.append({"file":file,"input_sha256":pin["sha256"],
                             "accounts":[{"account_index":u,"account_address":addresses[u],
                                          "anchor_roles":sorted(anchor[u]),"attained_roles":sorted(attained[u])}
                                         for u in sorted(users)]})
        for k,v in independent.items():
            if isinstance(v,int): totals[k]+=v
        totals["singleton_witness_evaluations"]+=singleton_checks
        totals["account_profiles_checked"]+=len(users)
        anchor_hist.update("-".join(sorted(rs)) or "EMPTY" for rs in anchor.values())
        attained_hist.update("-".join(sorted(rs)) or "EMPTY" for rs in attained.values())
    assert len(checks)==100 and len(certs)==len(assignments)==len(comparison)==100
    assert (totals["m"],totals["candidate_edges"],totals["account_profiles_checked"])==(3037,423520,28368)
    assert (totals["envelope_upper"],totals["no_issue_upper"],totals["typed_upper"])==(89,15,-18)
    assert totals["exact_upper_claim"]==totals["anchor_difference"]+totals["matching_size"]==-18
    assert totals["typed_slack"]==0 and eligible_reactor_bundles==7
    write("independent_per_graph_verification.json",checks)
    write("independently_replayed_account_profiles.json",profile_rows)
    summary={"status":"all certificate, edge-regeneration, domain and full-role replay checks passed",
             "graphs":100,"totals":dict(totals),"eligible_reactor_bundles_all_singleton":eligible_reactor_bundles,
             "attained_REP_only":attained_hist["REP"],"attained_COM_only":attained_hist["COM"],
             "anchor_histogram":dict(anchor_hist),"attained_histogram":dict(attained_hist),
             "checker_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             "independence_scope":"Separate raw parser and role evaluator; no import of construction code."}
    write("independent_verification_summary.json",summary)
    print(json.dumps({k:v for k,v in summary.items() if k not in {"anchor_histogram","attained_histogram"}},indent=2))


if __name__=="__main__": main()
