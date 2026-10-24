#!/usr/bin/env python3
"""Construct the fixed R REP/COM exact endpoint and matching/cover certificates."""
from collections import defaultdict, deque, Counter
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


BIT = {"DEV":1,"REP":2,"MER":4,"REV":8,"COM":16,"CHE":32}
QUAL = {"ISSUE","PULL","REVIEW"}
ELIGIBLE = QUAL | {"COMMIT","COMMENT"}


def dump(name,value):
    (OUT/name).write_text(json.dumps(with_input_identity(value),indent=2,ensure_ascii=False,sort_keys=True)+"\n",encoding="utf-8")


def parse(path, pin):
    raw=path.read_bytes()
    assert len(raw)==pin["bytes"] and hashlib.sha256(raw).hexdigest()==pin["sha256"]
    g=json.loads(raw)[1]["graphJSON"][1]
    addresses=g["sortedNodeAddresses"]
    present={n["index"] for n in g["nodes"]}
    kinds={}
    accounts=set()
    for i in present:
        a=addresses[i]
        if a[:2]!=["sourcecred","github"]:
            continue
        if a[2] in ELIGIBLE:
            kinds[i]=a[2]
        elif a[2]=="USERLIKE" and a[3] in {"USER","BOT"}:
            accounts.add(i)
    author_sets=defaultdict(set)
    raw_targets=set()
    parents=defaultdict(set)
    merged=set()
    reactions=defaultdict(set)
    for e in g["edges"]:
        typ=e["address"][2]; src=e["srcIndex"]; dst=e["dstIndex"]
        if typ=="AUTHORS" and dst in kinds:
            raw_targets.add(dst)
            if src in accounts:
                author_sets[dst].add(src)
        if src not in present or dst not in present:
            continue
        if typ=="HAS_PARENT" and kinds.get(src)=="COMMENT" and kinds.get(dst) in QUAL:
            parents[src].add(dst)
        elif typ=="MERGED_AS" and kinds.get(src)=="PULL" and kinds.get(dst)=="COMMIT":
            merged.add(dst)
        elif typ=="REACTS" and src in accounts and kinds.get(dst) in QUAL|{"COMMENT"}:
            reactions[src].add(dst)
    assert all(len(author_sets[o])==1 for o in raw_targets)
    assert all(len(p)<=1 for p in parents.values())
    authors={o:next(iter(author_sets[o])) if author_sets[o] else None for o in kinds}
    missing=set(kinds)-raw_targets
    assert all((authors[o] is None)==(o in missing) for o in kinds)
    parent={c:next(iter(ps)) for c,ps in parents.items() if ps}
    assert all(c in parent for c in missing if kinds[c]=="COMMENT")
    return {"addresses":addresses,"accounts":accounts,"kinds":kinds,"authors":authors,
            "missing":missing,"parents":parent,"merged":merged,
            "reactions":dict(reactions)}


def direct(data,o):
    return {"ISSUE":2,"PULL":1,"REVIEW":8,"COMMIT":4 if o in data["merged"] else 1}.get(data["kinds"][o],0)


def anchor_and_envelopes(d):
    q={u:0 for u in d["accounts"]}
    lo={u:0 for u in q}
    hi={u:0 for u in q}
    for o,author in d["authors"].items():
        if author is None:
            continue
        role=direct(d,o)
        if role:
            q[author]|=role; lo[author]|=role
        elif o in d["parents"]:
            p=d["parents"][o]
            route=direct(d,p) if d["authors"][p]==author else 16
            q[author]|=route
            if p in d["missing"]:
                hi[author]|=direct(d,p)|16
            else:
                lo[author]|=route
    direct_possible=0
    comments=[]
    for o in d["missing"]:
        direct_possible|=direct(d,o)
        if d["kinds"][o]=="COMMENT":
            comments.append(o)
    for u in q:
        hi[u]|=direct_possible
        for c in comments:
            p=d["parents"][c]
            if p in d["missing"]:
                hi[u]|=direct(d,p)|16
            else:
                hi[u]|=direct(d,p) if d["authors"][p]==u else 16
        for target in d["reactions"].get(u,set()):
            if d["authors"][target]!=u:
                q[u]|=32
                if target in d["missing"]:
                    hi[u]|=32
                else:
                    lo[u]|=32
        hi[u]|=lo[u]
        assert lo[u]&q[u]==lo[u] and q[u]&hi[u]==q[u]
    return q,lo,hi


def candidates(d,q):
    adj={o:set() for o in sorted(d["missing"])}
    nonissue={o for o in d["missing"] if d["kinds"][o] in {"COMMIT","PULL","REVIEW"}}
    comments={o for o in d["missing"] if d["kinds"][o]=="COMMENT"}
    counters=Counter()
    for u,mask in q.items():
        if mask==2:
            for o in nonissue:
                adj[o].add(u); counters["REP_departure_edges"]+=1
            for c in comments:
                p=d["parents"][c]
                if not (d["kinds"][p]=="ISSUE" and d["authors"][p]==u):
                    adj[c].add(u); counters["REP_departure_edges"]+=1
        elif mask==0:
            for c in comments:
                adj[c].add(u); counters["empty_COM_arrival_edges"]+=1
        elif mask in {32,48}:
            targets=d["reactions"].get(u,set())
            fixed_other={o for o in targets if o not in d["missing"] and d["authors"][o]!=u}
            needed=targets&d["missing"]
            if fixed_other or not needed<=comments:
                continue
            assert needed
            assert len(needed)==1, "A multi-object positive bundle invalidates this matching reduction"
            o=next(iter(needed))
            adj[o].add(u); counters["reactor_COM_arrival_edges"]+=1
    return {o:sorted(us) for o,us in sorted(adj.items())},dict(counters)


def edge_hash(adj):
    h=hashlib.sha256()
    for o,users in sorted(adj.items()):
        for u in users:
            h.update(f"{o},{u}\n".encode())
    return h.hexdigest()


def maximum_matching_and_cover(adj):
    left=sorted(adj); ml={}; mr={}; dist={}; infinity=len(left)+1
    def bfs():
        todo=deque()
        for o in left:
            dist[o]=0 if o not in ml else infinity
            if o not in ml: todo.append(o)
        found=False
        while todo:
            o=todo.popleft()
            for u in adj[o]:
                if u not in mr:
                    found=True
                elif dist[mr[u]]==infinity:
                    dist[mr[u]]=dist[o]+1; todo.append(mr[u])
        return found
    def dfs(o):
        for u in adj[o]:
            if u not in mr or (dist[mr[u]]==dist[o]+1 and dfs(mr[u])):
                ml[o]=u; mr[u]=o; return True
        dist[o]=infinity
        return False
    while bfs():
        for o in left:
            if o not in ml: dfs(o)
    # Alternating reachability from every unmatched left vertex.
    zl={o for o in left if o not in ml}; zr=set(); todo=deque(sorted(zl))
    while todo:
        o=todo.popleft()
        for u in adj[o]:
            if ml.get(o)==u or u in zr: continue
            zr.add(u)
            if u in mr and mr[u] not in zl:
                zl.add(mr[u]); todo.append(mr[u])
    cl=set(left)-zl; cr=zr
    assert len(cl)+len(cr)==len(ml)
    assert all(o in cl or u in cr for o in left for u in adj[o])
    assert len(set(ml.values()))==len(ml)
    assert all(u in adj[o] for o,u in ml.items())
    return ml,cl,cr


def main():
    configure()
    dump("matching_implementation_identity.json", {"file": Path(__file__).name,
         "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "schema_version": SCHEMA_VERSION})
    pins=json.loads(PIN_PATH.read_text())["files"]
    certificates=[]; assignments=[]; rows=[]; anchor_hist=Counter(); totals=Counter()
    for rel,pin in sorted(pins.items()):
        if not rel.startswith("science/inputs/graphs/") or not rel.endswith(".json"): continue
        d=parse(INPUT_ROOT/rel,pin)
        q,lo,hi=anchor_and_envelopes(d)
        adj,classes=candidates(d,q)
        match,cl,cr=maximum_matching_and_cover(adj)
        r=sum(x==2 for x in q.values()); b=sum(x==16 for x in q.values())
        f=sum(lo[u]==2 and hi[u]==2 for u in q)
        p=sum(lo[u]&~16==0 and hi[u]&16!=0 for u in q)
        c=sum(d["kinds"][o]=="COMMENT" for o in d["missing"])
        t=sum(d["kinds"][o] in {"COMMIT","PULL","REVIEW"} for o in d["missing"])
        m=len(d["missing"]); base=b-r
        envelope=base+min(m,(r-f)+(p-b))
        noissue=base+min(t+c,(r-f)+(p-b))
        typed=base+min(t+c,(r-f)+min(c,p-b))
        exact=base+len(match)
        assert exact<=typed<=noissue<=envelope
        edge_count=sum(map(len,adj.values()))
        row={"file":Path(rel).name,"r":r,"b":b,"f":f,"p":p,"c":c,"t":t,"m":m,
             "anchor_difference":base,"envelope_upper":envelope,"no_issue_upper":noissue,
             "typed_upper":typed,"matching_size":len(match),"exact_upper_claim":exact,
             "typed_slack":typed-exact,"candidate_edges":edge_count,**classes}
        rows.append(row)
        certificates.append({"file":Path(rel).name,"input_sha256":pin["sha256"],
            "candidate_edges":edge_count,"canonical_edge_sha256":edge_hash(adj),
            "matching":[{"object_index":o,"account_index":u} for o,u in sorted(match.items())],
            "vertex_cover":{"object_indices":sorted(cl),"account_indices":sorted(cr)},
            "matching_size":len(match),"cover_size":len(cl)+len(cr)})
        assignments.append({"file":Path(rel).name,"input_sha256":pin["sha256"],
            "assignments":[{"object_index":o,"object_address":d["addresses"][o],
                            "author_index":match.get(o),
                            "author_address":d["addresses"][match[o]] if o in match else "EXTERNAL"}
                           for o in sorted(d["missing"])]})
        anchor_hist.update(q.values())
        for key in ("anchor_difference","envelope_upper","no_issue_upper","typed_upper",
                    "matching_size","exact_upper_claim","typed_slack","candidate_edges","m"):
            totals[key]+=row[key]
    assert len(rows)==100
    assert (totals["anchor_difference"],totals["envelope_upper"],totals["no_issue_upper"],totals["typed_upper"])==(-1423,89,15,-18)
    assert (anchor_hist[2],anchor_hist[16],anchor_hist[32],sum(anchor_hist.values()),totals["m"])==(4988,3565,11759,28368,3037)
    assert totals["candidate_edges"]==423520
    dump("matching_vertex_cover_certificates.json",certificates)
    dump("complete_author_assignments.json",assignments)
    dump("per_graph_comparison.json",rows)
    summary={"status":"matching and cover emitted; verify_r.py must independently verify them",
        "graphs":len(rows),"totals":dict(totals),
        "typed_slack_graphs":sum(r["typed_slack"]>0 for r in rows),
        "anchor_role_mask_histogram":dict(anchor_hist),"role_bits":BIT}
    dump("builder_summary.json",summary)
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()
