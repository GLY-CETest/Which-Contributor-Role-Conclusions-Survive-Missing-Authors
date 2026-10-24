#!/usr/bin/env python3
"""Construct T/P exact endpoints with standard matching and all 38 exceptional T branches."""
from collections import Counter, deque, defaultdict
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


OBJECT={"ISSUE","PULL","REVIEW","COMMIT","COMMENT"}
QUAL={"ISSUE","PULL","REVIEW"}
EXT=-1


def save(name,value):
    (OUT/name).write_text(json.dumps(with_input_identity(value),indent=2,ensure_ascii=False,sort_keys=True)+"\n",encoding="utf-8")





def read_graph(path,pin):
    blob=path.read_bytes()
    assert len(blob)==pin["bytes"] and hashlib.sha256(blob).hexdigest()==pin["sha256"]
    g=json.loads(blob)[1]["graphJSON"][1];addresses=g["sortedNodeAddresses"]
    present={n["index"] for n in g["nodes"]}
    people={i for i in present if addresses[i][:3]==["sourcecred","github","USERLIKE"] and addresses[i][3] in {"USER","BOT"}}
    counted={i for i in people if addresses[i][3]=="USER"}
    kinds={i:addresses[i][2] for i in present if addresses[i][:2]==["sourcecred","github"] and addresses[i][2] in OBJECT}
    known=defaultdict(set);raw_author_targets=set();parent=defaultdict(set);merged=set();reactions=defaultdict(set)
    for e in g["edges"]:
        tag=e["address"][2];s=e["srcIndex"];t=e["dstIndex"]
        if tag=="AUTHORS" and t in kinds:
            raw_author_targets.add(t)
            if s in people:known[t].add(s)
        if s not in present or t not in present:continue
        if tag=="HAS_PARENT" and kinds.get(s)=="COMMENT" and kinds.get(t) in QUAL:parent[s].add(t)
        elif tag=="MERGED_AS" and kinds.get(s)=="PULL" and kinds.get(t)=="COMMIT":merged.add(t)
        elif tag=="REACTS" and s in counted and kinds.get(t) in QUAL|{"COMMENT"}:reactions[s].add(t)
    assert all(len(known[o])==1 for o in raw_author_targets),"multi/dangling known author"
    assert all(len(ps)<=1 for ps in parent.values()),"multiple qualifying parents"
    missing=set(kinds)-raw_author_targets
    authors={o:next(iter(known[o])) if o in raw_author_targets else EXT for o in kinds}
    parents={c:next(iter(ps)) for c,ps in parent.items() if ps}
    comments={o for o in missing if kinds[o]=="COMMENT"}
    assert comments<=parents.keys()
    return addresses,counted,people-counted,kinds,authors,missing,comments,parents,merged,dict(reactions)

def inspect(path,pin):
    addresses,users,bots,kinds,authors,missing,comments,parents,merged,reactions=read_graph(path,pin)
    def direct(o):
        return {"ISSUE":"REP","PULL":"DEV","REVIEW":"REV","COMMIT":"MER" if o in merged else "DEV"}.get(kinds[o])
    def comment_route(c,u,j,own_override=None):
        if c not in parents:return None
        p=parents[c];own=(authors[p]==u) if own_override is None else own_override
        if own:return direct(p)
        if kinds[p]=="ISSUE":return "COM"
        if j=="P" and kinds[p]=="PULL":return "REV"
        return None
    fixed_reactions={u:{o for o in reactions.get(u,()) if o not in missing and authors[o]!=u} for u in users}
    required={u:set(reactions.get(u,()))&missing for u in users}
    known_bot_other_reactions=sum(sum(authors[o] in bots for o in fixed_reactions[u]) for u in users)
    t=sum(kinds[o] in {"COMMIT","PULL","REVIEW"} for o in missing)
    rows=[]
    for j in ("T","P"):
        q={u:set() for u in users};low={u:set() for u in users};high={u:set() for u in users}
        for o,u in authors.items():
            if u not in users:continue
            role=direct(o)
            if role:q[u].add(role);low[u].add(role)
            elif o in parents:
                role=comment_route(o,u,j)
                if role:q[u].add(role)
                if parents[o] in missing:
                    for own in (False,True):
                        possible=comment_route(o,u,j,own)
                        if possible:high[u].add(possible)
                elif role:low[u].add(role)
        direct_possible={direct(o) for o in missing}-{None}
        for u in users:
            high[u]|=direct_possible
            for c in comments:
                if parents[c] in missing:
                    for own in (False,True):
                        role=comment_route(c,u,j,own)
                        if role:high[u].add(role)
                else:
                    role=comment_route(c,u,j)
                    if role:high[u].add(role)
            if fixed_reactions[u]:q[u].add("CHE");low[u].add("CHE")
            if required[u]:q[u].add("CHE");high[u].add("CHE")
            high[u]|=low[u]
        reporters={u for u in users if q[u]=={"REP"}}
        empty={u for u in users if not q[u]}
        c_issue={c for c in comments if kinds[parents[c]]=="ISSUE"}
        x_edges=0
        for u in reporters:
            x_edges+=t+sum(comment_route(c,u,j) not in {None,"REP"} for c in comments)
        empty_edges=0
        for u in empty:
            assert not required[u] and not fixed_reactions[u]
            productive={c for c in comments if comment_route(c,u,j)=="COM"}
            assert productive==c_issue  # A known own Issue would supply REP.
            empty_edges+=len(productive)
        reactor_accounts=[];rejections=Counter();widths=Counter();unique_bundles=set()
        for u in sorted(users):
            if q[u] not in ({"CHE"},{"COM","CHE"}):continue
            if fixed_reactions[u]:rejections["fixed_other_reaction"]+=1;continue
            Q=required[u];assert Q
            if not Q<=comments:rejections["noncomment_required"]+=1;continue
            productive={c for c in comments if comment_route(c,u,j)=="COM"}
            harmful={c for c in comments if comment_route(c,u,j) not in {None,"COM"}}
            neutral=comments-productive-harmful
            if Q&harmful:rejections["harmful_required"]+=1;continue
            if "COM" in q[u] or Q&productive:
                bundles=[frozenset(Q)];branch="mandatory_core_suffices"
            else:
                bundles=[frozenset(Q|{c}) for c in sorted(productive)];branch="extra_productive_comment"
            if not bundles:rejections["no_COM_source"]+=1;continue
            for b in bundles:widths[len(b)]+=1;unique_bundles.add(b)
            reactor_accounts.append({"account_index":u,"account_address":addresses[u],"anchor_roles":sorted(q[u]),
                "branch":branch,"required_indices":sorted(Q),"required_parent_types":[kinds[parents[c]] for c in sorted(Q)],
                "required_productive":len(Q&productive),"required_neutral":len(Q&neutral),
                "productive_choices":len(productive),"neutral_comments":len(neutral),"harmful_comments":len(harmful),
                "bundle_count":len(bundles),"bundle_width":len(bundles[0]),"bundles":[sorted(b) for b in bundles]})
        # Candidate counts and conflict structure only: no packing or matching.
        multi_columns=[(a["account_index"],frozenset(b)) for a in reactor_accounts for b in a["bundles"] if len(b)>1]
        seen=set();components=[]
        for i in range(len(multi_columns)):
            if i in seen:continue
            todo=[i];component=set()
            while todo:
                k=todo.pop()
                if k in component:continue
                component.add(k);u,b=multi_columns[k]
                todo.extend(l for l,(v,cset) in enumerate(multi_columns) if l not in component and (u==v or b&cset))
            seen|=component;components.append(len(component))
        hist=Counter("-".join(sorted(rs)) or "EMPTY" for rs in q.values())
        r=len(reporters);b=hist["COM"];f=sum(low[u]==high[u]=={"REP"} for u in users)
        p=sum(low[u]<={"COM"} and "COM" in high[u] for u in users);c=len(comments);m=len(missing);base=b-r
        actual_widths=Counter(widths);actual_widths[1]+=x_edges+empty_edges
        rows.append({"file":path.name,"input_sha256":pin["sha256"],"model":j,"accounts":len(users),"known_bot_accounts":len(bots),
            "missing":m,"missing_types":dict(Counter(kinds[o] for o in missing)),
            "missing_comment_parent_types":dict(Counter(kinds[parents[c]] for c in comments)),
            "known_BOT_other_reaction_witnesses":known_bot_other_reactions,
            "anchor_histogram":dict(hist),"r":r,"b":b,"f":f,"p":p,"c":c,"t":t,"anchor_difference":base,
            "envelope_upper":base+min(m,r-f+p-b),"no_issue_upper":base+min(t+c,r-f+p-b),
            "typed_upper":base+min(t+c,r-f+min(c,p-b)),
            "empty_accounts":len(empty),"X_singleton_columns":x_edges,"empty_Y_singleton_columns":empty_edges,
            "reactor_Y_candidate_accounts":len(reactor_accounts),"reactor_Y_columns":sum(a["bundle_count"] for a in reactor_accounts),
            "reactor_bundle_widths":dict(widths),"all_bundle_widths":dict(actual_widths),
            "unique_reactor_object_bundles":len(unique_bundles),"reactor_rejections":dict(rejections),
            "reactor_candidates":reactor_accounts,"multi_column_conflict_component_sizes":sorted(components,reverse=True),
            "max_candidates_one_reactor":max([0]+[a["bundle_count"] for a in reactor_accounts])})
    return rows

def roles_and_columns(data,model):
    addresses,users,bots,kinds,authors,missing,comments,parents,merged,reactions=data
    def direct(o):
        return {"ISSUE":"REP","PULL":"DEV","REVIEW":"REV","COMMIT":"MER" if o in merged else "DEV"}.get(kinds[o])
    def route(c,u):
        if c not in parents:return None
        p=parents[c]
        if authors[p]==u:return direct(p)
        if kinds[p]=="ISSUE":return "COM"
        if model=="P" and kinds[p]=="PULL":return "REV"
        return None
    q={u:set() for u in users}
    for o,u in authors.items():
        if u not in users:continue
        role=direct(o) or route(o,u)
        if role:q[u].add(role)
    for u,targets in reactions.items():
        if any(authors[o]!=u for o in targets):q[u].add("CHE")
    adj={o:set() for o in sorted(missing)};multi=[];counts=Counter()
    for u in sorted(users):
        if q[u]=={"REP"}:
            choices={o for o in missing if kinds[o] in {"COMMIT","PULL","REVIEW"}}
            choices|={c for c in comments if route(c,u) not in {None,"REP"}}
            for o in choices:adj[o].add(u)
            counts["X_singleton_columns"]+=len(choices)
        elif q[u]<={"COM","CHE"} and q[u]!={"COM"}:
            targets=reactions.get(u,set())
            if any(o not in missing and authors[o]!=u for o in targets):continue
            required=targets&missing
            if not required<=comments:continue
            productive={c for c in comments if route(c,u)=="COM"}
            harmful={c for c in comments if route(c,u) not in {None,"COM"}}
            if required&harmful:continue
            bundles=[frozenset(required)] if "COM" in q[u] or required&productive else [frozenset(required|{c}) for c in sorted(productive)]
            for bundle in bundles:
                assert bundle
                if len(bundle)==1:adj[next(iter(bundle))].add(u)
                else:multi.append((u,bundle))
            counts["empty_Y_singleton_columns" if not q[u] else "reactor_Y_columns"]+=len(bundles)
    return q,{o:sorted(v) for o,v in adj.items()},sorted(multi,key=lambda z:(z[0],sorted(z[1]))),dict(counts)


def digest_edges(adj):
    h=hashlib.sha256()
    for o,users in sorted(adj.items()):
        for u in users:h.update(f"{o},{u}\n".encode())
    return h.hexdigest()


def matching_and_cover(adj):
    left=sorted(adj);ml={};mr={};dist={};inf=len(left)+1
    def bfs():
        todo=deque();found=False
        for o in left:
            dist[o]=0 if o not in ml else inf
            if o not in ml:todo.append(o)
        while todo:
            o=todo.popleft()
            for u in adj[o]:
                if u not in mr:found=True
                elif dist[mr[u]]==inf:dist[mr[u]]=dist[o]+1;todo.append(mr[u])
        return found
    def dfs(o):
        for u in adj[o]:
            if u not in mr or dist[mr[u]]==dist[o]+1 and dfs(mr[u]):
                ml[o]=u;mr[u]=o;return True
        dist[o]=inf;return False
    while bfs():
        for o in left:
            if o not in ml:dfs(o)
    zl={o for o in left if o not in ml};zr=set();todo=deque(sorted(zl))
    while todo:
        o=todo.popleft()
        for u in adj[o]:
            if ml.get(o)==u or u in zr:continue
            zr.add(u)
            if u in mr and mr[u] not in zl:zl.add(mr[u]);todo.append(mr[u])
    cl=set(left)-zl;cr=zr
    assert len(cl)+len(cr)==len(ml)
    assert len(set(ml.values()))==len(ml)
    assert all(u in adj[o] for o,u in ml.items())
    assert all(o in cl or u in cr for o in left for u in adj[o])
    return ml,cl,cr


def main():
    configure()
    save("builder_identity.json", {"script": Path(__file__).name,
         "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "schema_version": SCHEMA_VERSION})
    pins=json.loads(PINS.read_text())["files"]
    all_certs=[];all_assignments=[];comparison=[];summary={j:Counter() for j in ("T","P")}
    for rel,pin in sorted(pins.items()):
        if not rel.startswith("science/inputs/graphs/") or not rel.endswith(".json"):continue
        file=Path(rel).name;data=read_graph(RAW/rel,pin)
        census={(r["model"],r["file"]):r for r in inspect(RAW/rel,pin)}
        addresses,users,bots,kinds,authors,missing,comments,parents,merged,reactions=data
        for model in ("T","P"):
            row=census[model,file];q,adj,multi,classes=roles_and_columns(data,model)
            assert Counter("-".join(sorted(v)) or "EMPTY" for v in q.values())==Counter(row["anchor_histogram"])
            assert all(classes.get(k,0)==row[k] for k in ("X_singleton_columns","empty_Y_singleton_columns","reactor_Y_columns"))
            if multi:
                assert model=="T" and file.startswith("00__netlify__") and len(multi)==37
                assert {u for u,b in multi}=={35993} and all(len(b)==2 and 15104 in b for u,b in multi)
            special=multi[0][0] if multi else None
            assert special is None or all(special not in us for us in adj.values())
            branches=[(None,frozenset())]+multi if multi else [(None,frozenset())]
            cert_branches=[];assignment_branches=[]
            base=row["anchor_difference"]
            for branch_index,(fixed_account,fixed_objects) in enumerate(branches):
                residual={o:[u for u in us if u!=special] for o,us in adj.items() if o not in fixed_objects}
                match,cover_l,cover_r=matching_and_cover(residual)
                fixed_gain=int(fixed_account is not None);gain=fixed_gain+len(match)
                internal=dict(match)
                for o in fixed_objects:
                    assert o not in internal and fixed_account not in match.values()
                    internal[o]=fixed_account
                branch={"branch_index":branch_index,"fixed_account_index":fixed_account,"fixed_object_indices":sorted(fixed_objects),
                    "fixed_bundle_gain":fixed_gain,"matching_size":len(match),"cover_size":len(cover_l)+len(cover_r),
                    "residual_candidate_edges":sum(map(len,residual.values())),"residual_edge_sha256":digest_edges(residual),
                    "matching":[{"object_index":o,"account_index":u} for o,u in sorted(match.items())],
                    "vertex_cover":{"object_indices":sorted(cover_l),"account_indices":sorted(cover_r)},
                    "total_gain":gain,"endpoint_claim":base+gain}
                cert_branches.append(branch)
                assignment_branches.append({"branch_index":branch_index,"assignments":[
                    {"object_index":o,"object_address":addresses[o],"author_index":internal.get(o),
                     "author_address":addresses[internal[o]] if o in internal else "EXTERNAL"} for o in sorted(missing)]})
            best=max(b["total_gain"] for b in cert_branches)
            chosen=next(b["branch_index"] for b in cert_branches if b["total_gain"]==best)
            exact=base+best;assert exact<=row["typed_upper"]
            shared={"file":file,"model":model,"input_sha256":pin["sha256"],"selected_branch_index":chosen}
            all_certs.append({**shared,"singleton_candidate_edges":sum(map(len,adj.values())),"singleton_edge_sha256":digest_edges(adj),
                "multi_object_columns":[{"account_index":u,"object_indices":sorted(b)} for u,b in multi],"branches":cert_branches})
            all_assignments.append({**shared,"branches":assignment_branches})
            outrow={k:row[k] for k in ("file","model","r","b","f","p","c","t","anchor_difference","envelope_upper","no_issue_upper","typed_upper")}
            outrow.update({"m":len(missing),"branch_count":len(branches),"selected_branch_index":chosen,
                "best_gain":best,"exact_endpoint_claim":exact,"typed_slack":row["typed_upper"]-exact,
                "singleton_candidate_edges":sum(map(len,adj.values())),"multi_object_columns":len(multi),
                "branch_gain_histogram":dict(Counter(b["total_gain"] for b in cert_branches))})
            comparison.append(outrow)
            for k in ("anchor_difference","envelope_upper","no_issue_upper","typed_upper","best_gain","exact_endpoint_claim","typed_slack","singleton_candidate_edges","multi_object_columns","m","branch_count"):
                summary[model][k]+=outrow[k]
    assert len(all_certs)==len(all_assignments)==len(comparison)==200
    assert summary["T"]["branch_count"]==137 and summary["P"]["branch_count"]==100
    save("all_matching_cover_certificates.json",all_certs)
    save("all_branch_author_assignments.json",all_assignments)
    selected=[]
    for project in all_assignments:
        branch=project["branches"][project["selected_branch_index"]]
        record={k:project[k] for k in ("file","model","input_sha256","selected_branch_index")}
        record["assignments"]=branch["assignments"]
        selected.append(record)
    save("selected_complete_author_assignments.json",selected)
    save("per_graph_comparison.json",comparison)
    result={"status":"constructor completed; verify_tp.py must independently verify all branches","models":{j:dict(v) for j,v in summary.items()}}
    save("builder_summary.json",result);print(json.dumps(result,indent=2))


if __name__=="__main__":main()
