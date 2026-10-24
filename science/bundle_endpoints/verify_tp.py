#!/usr/bin/env python3
"""Independently verify all T/P edges, bundle families, branches, author assignments and role profiles."""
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


NAMES=("REP","COM","CHE","DEV","REV","MER")
EXT=-1
QUAL={"ISSUE","PULL","REVIEW"}


def write(name,value):
    (OUT/name).write_text(json.dumps(with_input_identity(value),indent=2,ensure_ascii=False,sort_keys=True)+"\n",encoding="utf-8")


def parse_raw(path,pin):
    raw=path.read_bytes();assert len(raw)==pin["bytes"] and hashlib.sha256(raw).hexdigest()==pin["sha256"]
    g=json.loads(raw)[1]["graphJSON"][1];address=g["sortedNodeAddresses"]
    present={n["index"] for n in g["nodes"]}
    users={i for i in present if address[i][:4]==["sourcecred","github","USERLIKE","USER"]}
    bots={i for i in present if address[i][:4]==["sourcecred","github","USERLIKE","BOT"]}
    types={i:address[i][2] for i in present if address[i][:2]==["sourcecred","github"] and address[i][2] in QUAL|{"COMMENT","COMMIT"}}
    auth=defaultdict(set);raw_targets=set();pe=defaultdict(set);merge=set();react=defaultdict(set)
    for e in g["edges"]:
        tag=e["address"][2];a=e["srcIndex"];b=e["dstIndex"]
        if tag=="AUTHORS" and b in types:
            raw_targets.add(b)
            if a in users|bots:auth[b].add(a)
        if a not in present or b not in present:continue
        if tag=="HAS_PARENT" and types.get(a)=="COMMENT" and types.get(b) in QUAL:pe[a].add(b)
        if tag=="MERGED_AS" and types.get(a)=="PULL" and types.get(b)=="COMMIT":merge.add(b)
        if tag=="REACTS" and a in users and types.get(b) in QUAL|{"COMMENT"}:react[a].add(b)
    assert all(len(auth[o])==1 for o in raw_targets)
    assert all(len(v)<=1 for v in pe.values())
    unknown=set(types)-raw_targets
    author0={o:(next(iter(auth[o])) if o in raw_targets else EXT) for o in types}
    parent={c:next(iter(v)) for c,v in pe.items() if v}
    comments={o for o in unknown if types[o]=="COMMENT"};assert comments<=parent.keys()
    return address,users,bots,types,unknown,comments,parent,merge,dict(react),author0


def direct(typ,merged=False):
    if typ=="ISSUE":return 0
    if typ=="PULL":return 3
    if typ=="REVIEW":return 4
    if typ=="COMMIT":return 5 if merged else 3
    return None


def comment(model,parent_type,own):
    if own:return direct(parent_type)
    if parent_type=="ISSUE":return 1
    if model=="P" and parent_type=="PULL":return 4
    return None


def replay(model,users,types,parent,merge,react,authors):
    owned={u:[] for u in users}
    for o,u in authors.items():
        if u in users:owned[u].append(o)
    profiles={}
    for u in users:
        roles=set()
        for o in owned[u]:
            r=direct(types[o],o in merge)
            if r is None and o in parent:
                p=parent[o];r=comment(model,types[p],authors[p]==u)
            if r is not None:roles.add(NAMES[r])
        if any(authors[o]!=u for o in react.get(u,())):roles.add("CHE")
        profiles[u]=frozenset(roles)
    return profiles,owned


def score(roles):
    return int(roles=={"COM"})-int(roles=={"REP"})


def count_score(counts):
    return int(counts[1]>0 and sum(n>0 for n in counts)==1)-int(counts[0]>0 and sum(n>0 for n in counts)==1)


def witnesses(model,users,types,unknown,parent,merge,react,author0,owned):
    counters={u:[0]*6 for u in users};by_parent=defaultdict(Counter)
    Q={u:set(react.get(u,()))&unknown for u in users}
    F={u:{o for o in react.get(u,()) if o not in unknown and author0[o]!=u} for u in users}
    for u in users:
        for o in owned[u]:
            r=direct(types[o],o in merge)
            if r is None and o in parent:
                p=parent[o];r=comment(model,types[p],author0[p]==u)
                if p in unknown:by_parent[p][u]+=1
            if r is not None:counters[u][r]+=1
        counters[u][2]+=len(Q[u])+len(F[u])
    return counters,by_parent,Q,F


def regenerate(model,users,types,unknown,comments,parent,merge,author0,anchor,counts,by_parent,Q,F):
    adj={o:[] for o in sorted(unknown)};evaluations=0
    for o in sorted(unknown):
        d=direct(types[o],o in merge)
        for u in sorted(users):
            cs=counts[u].copy()
            r=d
            if r is None and o in parent:
                p=parent[o];r=comment(model,types[p],author0[p]==u)
            if r is not None:cs[r]+=1
            n=by_parent.get(o,{}).get(u,0)
            if n:
                old=comment(model,types[o],False);new=comment(model,types[o],True)
                if old is not None:cs[old]-=n
                assert new is not None;cs[new]+=n
            if o in Q[u]:cs[2]-=1
            assert min(cs)>=0
            delta=count_score(cs)-score(anchor[u]);assert delta<=1
            evaluations+=1
            if delta==1:adj[o].append(u)
    # Independent exact local witness evaluation of all possible mandatory cores
    # and all one-Comment extensions. No productive/harmful compiler is imported.
    multi=[];reactor_families=[]
    for u in sorted(users):
        if anchor[u] not in ({"CHE"},{"COM","CHE"}) or F[u] or not Q[u]<=comments:continue
        assert Q[u]
        def local_gain(S):
            cs=counts[u].copy()
            for o in S:
                p=parent[o];r=comment(model,types[p],author0[p]==u)
                if r is not None:cs[r]+=1
                if o in Q[u]:cs[2]-=1
            assert min(cs)>=0
            return count_score(cs)-score(anchor[u])
        if local_gain(Q[u])==1:bundles=[frozenset(Q[u])]
        else:bundles=[frozenset(Q[u]|{c}) for c in sorted(comments-Q[u]) if local_gain(Q[u]|{c})==1]
        for B in bundles:
            assert all(local_gain(B-{o})!=1 for o in B)
            if len(B)>1:multi.append((u,B))
            else:assert u in adj[next(iter(B))]
        if bundles:reactor_families.append((u,bundles))
    return adj,sorted(multi,key=lambda z:(z[0],sorted(z[1]))),evaluations,reactor_families


def edge_hash(adj):
    h=hashlib.sha256()
    for o,users in sorted(adj.items()):
        for u in users:h.update(f"{o},{u}\n".encode())
    return h.hexdigest()


def envelope(model,u,types,unknown,comments,parent,merge,react,author0,owned):
    low=set();high=set()
    for o in owned[u]:
        d=direct(types[o],o in merge)
        if d is not None:low.add(NAMES[d])
        elif o in parent:
            p=parent[o]
            possibilities=(False,True) if p in unknown else (author0[p]==u,)
            supplied=[]
            for own in possibilities:
                r=comment(model,types[p],own);supplied.append(set() if r is None else {NAMES[r]})
            low|=set.intersection(*supplied);high|=set.union(*supplied)
    for o in unknown:
        d=direct(types[o],o in merge)
        if d is not None:high.add(NAMES[d])
    for c in comments:
        p=parent[c]
        for own in ((False,True) if p in unknown else (author0[p]==u,)):
            r=comment(model,types[p],own)
            if r is not None:high.add(NAMES[r])
    for o in react.get(u,()):
        if o in unknown:high.add("CHE")
        elif author0[o]!=u:low.add("CHE")
    return low,high|low


def main():
    configure()
    certs={(c["model"],c["file"]):c for c in json.loads((CERT_DIR/"all_matching_cover_certificates.json").read_text())}
    assignments={(a["model"],a["file"]):a for a in json.loads((CERT_DIR/"all_branch_author_assignments.json").read_text())}
    comparisons={(r["model"],r["file"]):r for r in json.loads((CERT_DIR/"per_graph_comparison.json").read_text())}
    assert len(certs)==len(assignments)==len(comparisons)==200
    pins=json.loads(PINS.read_text())["files"]
    totals={j:Counter() for j in ("T","P")};checks=[];branch_checks=[];selected_profiles=[];parent_capacity_rows=[]
    for rel,pin in sorted(pins.items()):
        if not rel.startswith("science/inputs/graphs/") or not rel.endswith(".json"):continue
        file=Path(rel).name
        address,users,bots,types,unknown,comments,parent,merge,react,author0=parse_raw(RAW/rel,pin)
        for model in ("T","P"):
            cert=certs[model,file];assignment=assignments[model,file];row=comparisons[model,file]
            for item in (cert, assignment, row): require_input_identity(item, rel, pin)
            assert cert["input_sha256"]==assignment["input_sha256"]==pin["sha256"]
            anchor,owned=replay(model,users,types,parent,merge,react,author0)
            counts,by_parent,Q,F=witnesses(model,users,types,unknown,parent,merge,react,author0,owned)
            assert all(frozenset(NAMES[i] for i,n in enumerate(counts[u]) if n)==anchor[u] for u in users)
            adj,multi,evals,families=regenerate(model,users,types,unknown,comments,parent,merge,author0,anchor,counts,by_parent,Q,F)
            assert sum(map(len,adj.values()))==cert["singleton_candidate_edges"]==row["singleton_candidate_edges"]
            assert edge_hash(adj)==cert["singleton_edge_sha256"]
            assert [{"account_index":u,"object_indices":sorted(B)} for u,B in multi]==cert["multi_object_columns"]
            assert len(multi)==row["multi_object_columns"]
            if multi:assert model=="T" and file.startswith("00__netlify__") and len(multi)==37 and {u for u,B in multi}=={35993}
            special=multi[0][0] if multi else None
            expected_branches=[(None,frozenset())]+multi
            assert len(cert["branches"])==len(assignment["branches"])==row["branch_count"]==len(expected_branches)
            r=sum(q=={"REP"} for q in anchor.values());b=sum(q=={"COM"} for q in anchor.values());f=0;p=0
            for u in users:
                lo,hi=envelope(model,u,types,unknown,comments,parent,merge,react,author0,owned)
                assert lo<=anchor[u]<=hi
                f+=lo==hi=={"REP"};p+=lo<={"COM"}<=hi
            c=len(comments);t=sum(types[o] in {"COMMIT","PULL","REVIEW"} for o in unknown);m=len(unknown);base=b-r
            quantities={"r":r,"b":b,"f":f,"p":p,"c":c,"t":t,"m":m,"anchor_difference":base,
                "envelope_upper":base+min(m,r-f+p-b),"no_issue_upper":base+min(t+c,r-f+p-b),
                "typed_upper":base+min(t+c,r-f+min(c,p-b))}
            assert all(row[k]==v for k,v in quantities.items())
            branch_gains=[];chosen_profiles=None;chosen_internal=None
            for k,((fixed_account,fixed_objects),bc,ba) in enumerate(zip(expected_branches,cert["branches"],assignment["branches"])):
                assert k==bc["branch_index"]==ba["branch_index"]
                assert bc["fixed_account_index"]==fixed_account and bc["fixed_object_indices"]==sorted(fixed_objects)
                residual={o:[u for u in us if u!=special] for o,us in adj.items() if o not in fixed_objects}
                assert sum(map(len,residual.values()))==bc["residual_candidate_edges"] and edge_hash(residual)==bc["residual_edge_sha256"]
                match={e["object_index"]:e["account_index"] for e in bc["matching"]}
                assert len(match)==len(bc["matching"])==len(set(match.values()))
                assert all(o in residual and u in residual[o] for o,u in match.items())
                cover_l=set(bc["vertex_cover"]["object_indices"]);cover_r=set(bc["vertex_cover"]["account_indices"])
                assert len(cover_l)==len(bc["vertex_cover"]["object_indices"]) and len(cover_r)==len(bc["vertex_cover"]["account_indices"])
                assert cover_l<=set(residual) and cover_r<=users-{special}
                assert len(cover_l)+len(cover_r)==len(match)==bc["matching_size"]==bc["cover_size"]
                assert all(o in cover_l or u in cover_r for o,us in residual.items() for u in us)
                expected_internal=dict(match)
                for o in fixed_objects:
                    assert o not in expected_internal and fixed_account not in match.values()
                    expected_internal[o]=fixed_account
                entries=ba["assignments"]
                assert len(entries)==len(unknown) and {e["object_index"] for e in entries}==unknown
                authors=dict(author0);internal={}
                for e in entries:
                    o=e["object_index"];u=e["author_index"]
                    assert e["object_address"]==address[o] and (u is None or u in users)
                    assert e["author_address"]==("EXTERNAL" if u is None else address[u])
                    authors[o]=EXT if u is None else u
                    if u is not None:internal[o]=u
                assert internal==expected_internal
                assert all(authors[o]==author0[o] for o in types if o not in unknown)
                attained,_=replay(model,users,types,parent,merge,react,authors)
                for u in users:
                    if u in internal.values():assert score(attained[u])-score(anchor[u])==1
                    else:assert attained[u]==anchor[u]
                gain=len(match)+int(fixed_account is not None);value=sum(score(q) for q in attained.values())
                assert bc["fixed_bundle_gain"]==int(fixed_account is not None)
                assert gain==bc["total_gain"] and value==base+gain==bc["endpoint_claim"]<=quantities["typed_upper"]
                branch_gains.append(gain)
                profile_digest=hashlib.sha256()
                for u in sorted(users):profile_digest.update(f"{u}:{','.join(sorted(attained[u]))}\n".encode())
                branch_checks.append({"file":file,"model":model,"branch_index":k,"all_checks_passed":True,
                    "matching_size":len(match),"fixed_gain":int(fixed_account is not None),"gain":gain,"endpoint":value,
                    "attained_REP_only":sum(q=={"REP"} for q in attained.values()),"attained_COM_only":sum(q=={"COM"} for q in attained.values()),
                    "full_profile_sha256":profile_digest.hexdigest(),"internal_assignments":len(internal),"external_assignments":m-len(internal),
                    "account_profiles_replayed":len(users)})
                totals[model]["all_branch_account_profiles_replayed"]+=len(users)
                totals[model]["all_branch_missing_assignments_checked"]+=m
                if k==cert["selected_branch_index"]:chosen_profiles=attained;chosen_internal=internal
            # This qualified capacity explanation was originally post-hoc.
            # Its premise is rebuilt here from the independent local families.
            issue_comments={o for o in comments if types[parent[o]]=="ISSUE"}
            pull_comments={o for o in comments if types[parent[o]]=="PULL"}
            no_anchor_com=all("COM" not in anchor[u] for u,bs in families)
            every_y_productive=all(bool(B & issue_comments) for u,bs in families for B in bs)
            x_types_valid=True
            for o,people in adj.items():
                for u in people:
                    if anchor[u]=={"REP"}:
                        allowed=types[o] in {"COMMIT","PULL","REVIEW"} or o in issue_comments or (model=="P" and o in pull_comments)
                        x_types_valid &= allowed
                    elif not anchor[u]:
                        every_y_productive &= o in issue_comments
            qualified=no_anchor_com and every_y_productive and x_types_valid
            cap=None
            if qualified:
                cap=base+min(t+len(issue_comments)+(len(pull_comments) if model=="P" else 0),r-f+min(len(issue_comments),p-b))
                assert cap>=base+max(branch_gains)
            parent_capacity_rows.append({"file":file,"model":model,"condition_satisfied":qualified,
                "no_feasible_anchor_COM_candidate":no_anchor_com,"every_Y_requires_Issue_Comment":bool(every_y_productive),
                "X_required_resource_types_verified":bool(x_types_valid),"missing_issue_comments":len(issue_comments),
                "missing_pull_comments":len(pull_comments),"missing_review_comments":len(comments-issue_comments-pull_comments),
                "parent_type_capacity_upper":cap,"exact_endpoint":base+max(branch_gains),
                "remaining_slack":None if cap is None else cap-base-max(branch_gains)})
            best=max(branch_gains);selected=next(k for k,g in enumerate(branch_gains) if g==best)
            assert selected==cert["selected_branch_index"]==assignment["selected_branch_index"]==row["selected_branch_index"]
            assert chosen_profiles is not None and chosen_internal is not None
            assert best==row["best_gain"] and base+best==row["exact_endpoint_claim"]
            assert row["typed_slack"]==quantities["typed_upper"]-(base+best)
            assert {str(k):v for k,v in Counter(branch_gains).items()}==row["branch_gain_histogram"]
            selected_rep=sum(q=={"REP"} for q in chosen_profiles.values());selected_com=sum(q=={"COM"} for q in chosen_profiles.values())
            checks.append({**row,"all_checks_passed":True,"singleton_witness_evaluations":evals,
                "attained_REP_only":selected_rep,"attained_COM_only":selected_com,
                "selected_internal_assignments":len(chosen_internal),"selected_external_assignments":m-len(chosen_internal)})
            selected_profiles.append({"file":file,"model":model,"input_sha256":pin["sha256"],"selected_branch_index":selected,
                "accounts":[{"account_index":u,"account_address":address[u],"anchor_roles":sorted(anchor[u]),"attained_roles":sorted(chosen_profiles[u])} for u in sorted(users)]})
            for k in ("anchor_difference","envelope_upper","no_issue_upper","typed_upper","best_gain","exact_endpoint_claim","typed_slack","singleton_candidate_edges","multi_object_columns","m","branch_count"):
                totals[model][k]+=row[k]
            totals[model].update({"singleton_witness_evaluations":evals,"selected_account_profiles":len(users),
                "attained_REP_only":selected_rep,"attained_COM_only":selected_com,"selected_internal_assignments":len(chosen_internal),
                "selected_external_assignments":m-len(chosen_internal)})
    assert len(checks)==200 and len(branch_checks)==237
    for j,stages in (("T",(-171,-250,-286)),("P",(-179,-253,-286))):
        assert tuple(totals[j][k] for k in ("envelope_upper","no_issue_upper","typed_upper"))==stages
        assert totals[j]["selected_account_profiles"]==28324 and totals[j]["m"]==3037
        assert totals[j]["attained_COM_only"]-totals[j]["attained_REP_only"]==totals[j]["exact_endpoint_claim"]
    write("parent_type_capacity_explanation.json", {"analysis_origin":"post-hoc conditional explanation, not an unconditional T/P theorem",
        "formula":"base + min(t + c_I + 1[model=P]*c_L, (r-f) + min(c_I,p-b))",
        "condition_limit":"A feasible COM-CHE anchor may clear CHE using a neutral Comment; absent the checked premise, y<=c_I is invalid.",
        "all_200_conditions_satisfied":all(row["condition_satisfied"] for row in parent_capacity_rows),
        "all_200_capacity_bounds_attained":all(row["remaining_slack"]==0 for row in parent_capacity_rows),"rows":parent_capacity_rows})
    write("independent_per_graph_verification.json",checks)
    write("independent_all_branch_verification.json",branch_checks)
    write("independently_replayed_selected_profiles.json",selected_profiles)
    summary={"status":"all raw hash, edge regeneration, bundle family, branch coverage, matching-cover, domain and full-role replay checks passed",
        "graph_model_rows":len(checks),"verified_branches":len(branch_checks),"models":{j:dict(v) for j,v in totals.items()},
        "checker_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "independence_scope":"Separate raw parser and role evaluator; no import of construction or census code."}
    write("independent_verification_summary.json",summary);print(json.dumps(summary,indent=2))


if __name__=="__main__":main()
