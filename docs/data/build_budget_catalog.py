"""Rebuild/check migrated budget views against retained scientific records.
This performs record-level checks, not raw-graph replay or optimization.
"""
from pathlib import Path
import argparse, collections, csv, hashlib, io, json, re
ROOT = Path(__file__).resolve().parents[2]
DATA = Path(__file__).resolve().parent
CURRENT = "observed_run/majority/current"
HIST = "observed_run/majority/historical/fresh"
BASE = "science/reference/prior_core/structure_budget_analysis"
def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))
def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
def csv_text(fields, rows):
    f = io.StringIO(newline="")
    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
    w.writeheader(); w.writerows(rows)
    return f.getvalue()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--manuscript", type=Path)
    a=ap.parse_args()
    source=load(CURRENT+"/CURRENT_MINIMUM_BUDGETS_44.json")
    old={(r["index"],r["model"]):r for r in load(BASE+"/POST_ADDENDUM_SENSITIVE_BUDGETS.json")}
    records=load(CURRENT+"/NEW_FIVE_CERTIFICATE_CHECKS.json")
    new={(r["index"],r["model"]):(i,r) for i,r in enumerate(records)}
    pins=load("science/INPUT_GRAPHS.json")["graphs"]
    pin_by_id={int(Path(r["relative_path"]).name.split("__")[0]):(i,r) for i,r in enumerate(pins)}
    assert len(source)==44 and len(old)==39 and len(new)==5
    rows=[]; projects={}; used=set()
    for source_index,r in sorted(enumerate(source),key=lambda z:("RTP".index(z[1]["model"]),z[1]["index"])):
        idx,model=r["index"],r["model"]; key=idx,model
        assert key not in used; used.add(key)
        pi,pin=pin_by_id[idx]; graph=Path(pin["relative_path"]).name
        if key in old:
            p=BASE+"/"+old[key]["certificate_file"]; c=load(p)
            ptr="/complete_witness" if "complete_witness" in c else "/deterministically_pruned"
            witness=c[ptr[1:]]; summary=witness["summary"]; assignment=witness["assignments"]
            assert summary["D0"]==r["D0"] and summary["budget"]==r["budget"]
            assert summary["attained_D"]==r["attained_D"]
            assert summary["anchor_nonempty_denominator"]==r["anchor_nonempty_denominator"]
            assert c["source_graph_sha256"]==pin["sha256"]
            checkfile=HIST+"/prior_core/"+("VERIFIED_FOUR_PAIR_ADDITIONS.json" if ptr=="/complete_witness" else "VERIFIED_MINIMUM_BUDGETS.json")
            checkrows=load(checkfile); ci=next(i for i,x in enumerate(checkrows) if (x["index"],x["model"])==key)
            assert checkrows[ci]["budget"]==r["budget"]
            checker="science/reference/prior_core/structure_budget_verification/verify_structure_budgets.py"
            recordptr="/"+str(ci)
            construction="direct"
        else:
            ni,nr=new[key]; p=CURRENT+f"/{idx:02d}_{model}_generated_minimum.json"; c=load(p)
            ptr=""; assignment=c["assignments"]
            assert c["graph_sha256"]==pin["sha256"] and nr["generated_certificate_sha256"]==sha(p)
            assert c["budget"]==r["budget"] and c["attained"]["D"]==r["attained_D"]
            assert c["anchor"]["nonempty"]==r["anchor_nonempty_denominator"]
            checkfile=CURRENT+"/NEW_FIVE_CERTIFICATE_CHECKS.json";recordptr="/"+str(ni)
            checker="science/code/replay_injective_current.py";construction="matching"
        assert len(assignment)==r["missing_objects"]
        internal=[u for u in assignment.values() if u!=-1]
        assert len(internal)==r["budget"] and len(set(internal))==r["budget"]
        assert r["budget"]==(r["D0"]+1)//2
        assert r["attained_D"]==r["D0"]-2*r["budget"]<=0
        assert r["attained_nonempty_denominator"]==r["anchor_nonempty_denominator"]
        rows.append(dict(model=model,project_id=idx,repository=r["repo"],D0=r["D0"],k=r["budget"],
            final_D=r["attained_D"],N0=r["anchor_nonempty_denominator"],missing_objects=r["missing_objects"],
            construction_type=construction,graph_file=graph,graph_sha256=pin["sha256"],
            assignment_ref=p,assignment_pointer=ptr+"/assignments",certificate_ref=p,
            verification_record_ref=checkfile,verification_record_pointer=recordptr,checker_ref=checker,
            source_result_ref=CURRENT+"/CURRENT_MINIMUM_BUDGETS_44.json",source_result_pointer="/"+str(source_index)))
        projects[idx]=dict(project_id=idx,repository=r["repo"],repository_url="https://github.com/"+r["repo"],
            graph_file=graph,graph_sha256=pin["sha256"],input_manifest_ref="science/INPUT_GRAPHS.json",
            input_manifest_pointer="/graphs/"+str(pi))
    assert collections.Counter(r["model"] for r in rows)=={"R":14,"T":15,"P":15}
    assert collections.Counter(r["construction_type"] for r in rows)=={"direct":39,"matching":5}
    assert len(projects)==15 and (85,"R") not in used
    for r in rows:
        for k in ("assignment_ref","certificate_ref","verification_record_ref","checker_ref","source_result_ref"):
            assert (ROOT/r[k]).is_file(),(k,r[k])
    fields=list(rows[0])
    outputs={"majority-loss-budgets.csv":csv_text(fields,rows),
             "project-key.csv":csv_text(list(next(iter(projects.values()))),[projects[i] for i in sorted(projects)])}
    md=["# Complete minimum majority-loss budgets","","This is the complete 44-pair table migrated from the manuscript appendix. Values are generated from the retained current results; links identify the complete assignment and saved independent verification record. The columns have the same meaning as the manuscript: D0 is the all-external single-minus-multiple margin, k is the minimum internally assigned missing-object count, final D is its attained margin, N0 is the unchanged nonempty denominator, and m is the number of missing objects. A tie counts as majority loss. R85 is excluded because its anchor is already a constant tie.","",
    "There are 15 distinct projects, 14/15/15 rows for R/T/P, and 39 direct constructions plus 5 matching additions. Node indices in assignments refer to the pinned graph's sortedNodeAddresses array; -1 denotes the external account class. Full graph URLs and hashes are in the input manifests. JSON pointers in the CSV specify the exact assignment and record inside multi-case files.","",
    "[CSV with all paths and JSON pointers](majority-loss-budgets.csv) | [Project key](project-key.csv) | [Result catalog](../results-catalog.md)","",
    "| Model | ID | Project | D0 | k | Final D | N0 | m | Construction | Assignment | Saved check |",
    "|---|---:|---|---:|---:|---:|---:|---:|---|---|---|"]
    for r in rows:
        md.append(f'| {r["model"]} | {r["project_id"]} | {r["repository"]} | {r["D0"]} | {r["k"]} | {r["final_D"]} | {r["N0"]} | {r["missing_objects"]} | {r["construction_type"]} | [file](../../{r["assignment_ref"]}) | [record](../../{r["verification_record_ref"]}) |')
    md+=["","The direct category includes 35 retained pruned certificates and four separately retained direct constructions. The five matching additions are R73, T29, T66, T73, and P73. Their generation and checking records remain distinct from the earlier 39-certificate intermediate result.",
    "","To check these migrated views against saved records without downloading raw graphs, run from the repository root:",
    "","```sh","python -B docs/data/build_budget_catalog.py --check","```","",
    "This checks table fields, assignment sizes, internal-object counts, distinct recipients, pinned graph identities, saved-record correspondence, and generated links. It does not re-evaluate graph roles or re-run optimization; use the scientific replay entry points documented in the reproduction guide for those operations.",""]
    outputs["majority-loss-budgets.md"]="\n".join(md)
    comparisons={}
    if a.manuscript:
        manuscript=a.manuscript.read_text(encoding="utf-8-sig")
        texrows=re.findall(r"^([RTP]) & (\d+) & (\d+) & (\d+) & (\$?-?\d+\$?) & (\d+) & (\d+)\\\\", manuscript,re.M)
        expected={(x[0],int(x[1])):tuple(int(v.strip("$")) for v in x[2:]) for x in texrows}
        actual={(r["model"],r["project_id"]):(r["D0"],r["k"],r["final_D"],r["N0"],r["missing_objects"]) for r in rows}
        assert expected==actual, (len(expected),len(actual))
        comparisons={"manuscript_sha256":hashlib.sha256(a.manuscript.read_bytes()).hexdigest(),"all_44_tex_rows_equal":True}
    for name,content in outputs.items():
        path=DATA/name
        if a.check: assert path.read_text(encoding="utf-8")==content,name
        else:path.write_text(content,encoding="utf-8",newline="\n")
    report={"scope":"Saved-record migration checks only; no raw-graph evaluation or new optimizer run",
       "rows":len(rows),"projects":len(projects),"by_model":dict(collections.Counter(r["model"] for r in rows)),
       "construction_types":dict(collections.Counter(r["construction_type"] for r in rows)),
       "all_assignment_sizes_and_internal_budgets_match":True,"all_expected_record_paths_exist":True,
       "source_sha256":sha(CURRENT+"/CURRENT_MINIMUM_BUDGETS_44.json"),**comparisons}
    if not a.check:(DATA/"budget-migration-check.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
