#!/usr/bin/env python3
"""Standard-library endpoint regression, relocation and rejection tests.

Writes only to a fresh explicit --out. Relocation inputs are independent byte
copies, never hard links, before any permission or corruption test is applied.
"""
import argparse
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
MODULE=HERE.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    if isinstance(value,list):return [canonical(v) for v in value]
    if isinstance(value,dict):return {k:canonical(v) for k,v in value.items() if k not in {"input_path","input_bytes","input_sha256"}}
    return value


def canonical_hash(path):
    return hashlib.sha256(json.dumps(canonical(json.loads(path.read_text())),sort_keys=True,separators=(',',':')).encode()).hexdigest()


def input_snapshot(package):
    pins=json.loads((package/"EXPECTED_SCIENTIFIC_INPUTS.json").read_text())["files"]
    result={}
    for rel,pin in pins.items():
        p=package/rel
        assert p.stat().st_size==pin["bytes"] and digest(p)==pin["sha256"],rel
        result[rel]={"bytes":pin["bytes"],"sha256":pin["sha256"],"device":p.stat().st_dev,"inode":p.stat().st_ino}
    assert len(result)==103
    return result


def main():
    if not __debug__:raise SystemExit("Assertion-based tests must not use -O.")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--package-root",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--baseline-run",type=Path,help="Optional existing output parent containing r_build/r_verify/tp_build/tp_verify")
    args=ap.parse_args();package=args.package_root.resolve();out=args.out.resolve()
    if out.exists() and any(out.iterdir()):ap.error("--out must be absent or empty")
    assert package not in out.parents and out!=package
    out.mkdir(parents=True,exist_ok=True)
    before=input_snapshot(package)
    scripts=("build_r.py","verify_r.py","build_tp.py","verify_tp.py")
    source_hashes={s:digest(MODULE/s) for s in scripts}
    for s in scripts:
        tree=ast.parse((MODULE/s).read_text());imports=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):imports.extend(a.name for a in n.names)
            if isinstance(n,ast.ImportFrom):imports.append(n.module)
        assert set(imports)<={"argparse","collections","hashlib","json","pathlib","sys"}
        assert not any(t in (MODULE/s).read_text() for t in ("/workspace/","/root/","frozen_inputs_and_derivation","tp_feasibility","ebce_review_"))
    logs=[];failure_results=[]
    cwd=out/"unrelated working directory";cwd.mkdir()

    def execute(label,script,pkg,destination,cert=None,audited=False,expect_success=True,extra_python=()):
        destination.parent.mkdir(parents=True,exist_ok=True)
        command=[sys.executable,"-s","-B",*extra_python]
        if audited:command.extend([str(script.parent/"tests/isolated_run.py"),str(script)])
        else:command.append(str(script))
        command.extend(["--package-root",str(pkg),"--out",str(destination)])
        if cert is not None:command.extend(["--cert-dir",str(cert)])
        env=dict(os.environ);env.update(PYTHONPATH="",PYTHONNOUSERSITE="1",PYTHONHASHSEED="222" if audited else "111")
        completed=subprocess.run(command,cwd=cwd,env=env,text=True,capture_output=True,timeout=180)
        (out/(label+".stdout.txt")).write_text(completed.stdout)
        (out/(label+".stderr.txt")).write_text(completed.stderr)
        logs.append({"label":label,"command":command,"returncode":completed.returncode,"hash_seed":env["PYTHONHASHSEED"],"audited":audited})
        if expect_success:assert completed.returncode==0,(label,completed.stderr[-3000:])
        else:
            assert completed.returncode!=0,(label,"corrupt or forbidden run was accepted")
            assert not (destination/"independent_verification_summary.json").exists()
            failure_results.append({"test":label,"rejected":True,"returncode":completed.returncode})
        return completed

    def run_four(pkg,parent,audited):
        module=pkg/"science/bundle_endpoints"
        execute(parent.name+"_build_r",module/"build_r.py",pkg,parent/"r_build",audited=audited)
        execute(parent.name+"_verify_r",module/"verify_r.py",pkg,parent/"r_verify",parent/"r_build",audited=audited)
        execute(parent.name+"_build_tp",module/"build_tp.py",pkg,parent/"tp_build",audited=audited)
        execute(parent.name+"_verify_tp",module/"verify_tp.py",pkg,parent/"tp_verify",parent/"tp_build",audited=audited)

    baseline=args.baseline_run.resolve() if args.baseline_run else out/"baseline"
    if args.baseline_run:
        for script,stage in zip(scripts,("r_build","r_verify","tp_build","tp_verify")):
            identity=json.loads((baseline/stage/"RUN_IDENTITY.json").read_text())
            assert identity["program_sha256"]==source_hashes[script]
    else:run_four(package,baseline,False)
    gold=json.loads((HERE/"GOLDEN_PAYLOAD_HASHES.json").read_text())["stages"]

    def regress(parent):
        checks=[]
        for stage,files in gold.items():
            for name,expected in files.items():
                actual=canonical_hash(parent/stage/name);assert actual==expected,(stage,name,actual,expected)
                checks.append({"stage":stage,"file":name,"canonical_sha256":actual})
        r=json.loads((parent/"r_verify/independent_verification_summary.json").read_text())
        tp=json.loads((parent/"tp_verify/independent_verification_summary.json").read_text())
        assert r["totals"]["exact_upper_claim"]==-18
        assert tp["models"]["T"]["exact_endpoint_claim"]==-326 and tp["models"]["P"]["exact_endpoint_claim"]==-295
        cap=json.loads((parent/"tp_verify/parent_type_capacity_explanation.json").read_text())
        assert cap["all_200_conditions_satisfied"] and cap["all_200_capacity_bounds_attained"] and len(cap["rows"])==200
        assert {j:sum(x["parent_type_capacity_upper"] for x in cap["rows"] if x["model"]==j) for j in ("T","P")}=={"T":-326,"P":-295}
        return checks

    baseline_regression=regress(baseline)
    # A real minimal package: 4 scripts, pins and 100 raw graphs; no references,
    # old research files, previously generated census, or precomputed results.
    relocated=out/"relocated package with spaces"/"role-reproduction"
    (relocated/"science/bundle_endpoints/tests").mkdir(parents=True)
    shutil.copy2(package/"EXPECTED_SCIENTIFIC_INPUTS.json",relocated/"EXPECTED_SCIENTIFIC_INPUTS.json")
    for rel in before:
        if not rel.startswith("science/inputs/graphs/"):continue
        dest=relocated/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(package/rel,dest)
        assert (dest.stat().st_dev,dest.stat().st_ino)!=(before[rel]["device"],before[rel]["inode"])
    for s in scripts:shutil.copy2(MODULE/s,relocated/"science/bundle_endpoints"/s)
    shutil.copy2(HERE/"isolated_run.py",relocated/"science/bundle_endpoints/tests/isolated_run.py")
    relocated_before={str(p.relative_to(relocated)):digest(p) for p in relocated.rglob('*') if p.is_file()}
    for p in relocated.rglob('*'):
        if p.is_file():p.chmod(0o444)
    for p in sorted((p for p in relocated.rglob('*') if p.is_dir()),key=lambda p:len(p.parts),reverse=True):p.chmod(0o555)
    relocated.chmod(0o555)
    relocated_run=out/"relocated_run"
    run_four(relocated,relocated_run,True)
    relocation_regression=regress(relocated_run)
    assert relocated_before=={str(p.relative_to(relocated)):digest(p) for p in relocated.rglob('*') if p.is_file()}
    audit_reads=[]
    for stage in ("r_build","r_verify","tp_build","tp_verify"):
        audit=json.loads((relocated_run/stage/"FILE_ACCESS_AUDIT.json").read_text())
        assert audit["network_and_child_processes_forbidden"] and audit["writes_outside_output_forbidden"]
        forbidden=[p for p in audit["read_paths"] if any(t in p for t in ("reference/","TP_bundle_size_census","frozen_","research"))]
        assert not forbidden
        audit_reads.append({"stage":stage,"audited_read_count":len(audit["read_paths"]),"forbidden_read_count":0})
    # Fixture programs have no empirical input dependencies.
    for name in ("check_r_bundles.py","check_tp_bundles.py","check_3dm_reduction.py"):
        destination=out/"fixtures"/name.removesuffix('.py');destination.parent.mkdir(exist_ok=True)
        cmd=[sys.executable,"-s","-B",str(HERE/name),"--out",str(destination)]
        done=subprocess.run(cmd,cwd=cwd,text=True,capture_output=True,timeout=180)
        assert done.returncode==0,(name,done.stderr)
        logs.append({"label":name,"command":cmd,"returncode":done.returncode})
        (out/(name+".stdout.txt")).write_text(done.stdout)
    # Mutate independent certificate copies, never the originals.
    def bad_certificate(label,model,filename,mutator):
        parent=out/"negative"/label;cert=parent/"certificates"
        shutil.copytree(baseline/("r_build" if model=="R" else "tp_build"),cert)
        path=cert/filename;value=json.loads(path.read_text());mutator(value);path.write_text(json.dumps(value))
        execute(label,MODULE/("verify_r.py" if model=="R" else "verify_tp.py"),package,parent/"verification",cert,expect_success=False)
    def duplicate_account(rows):rows[0]["matching"][1]["account_index"]=rows[0]["matching"][0]["account_index"]
    def bad_cover(rows):
        c=rows[0]["vertex_cover"]
        (c["object_indices"] if c["object_indices"] else c["account_indices"]).pop()
    bad_certificate("duplicate_matching_account","R","matching_vertex_cover_certificates.json",duplicate_account)
    def duplicate_object(rows):rows[0]["matching"][1]["object_index"]=rows[0]["matching"][0]["object_index"]
    bad_certificate("duplicate_matching_object","R","matching_vertex_cover_certificates.json",duplicate_object)
    bad_certificate("invalid_author_domain","R","complete_author_assignments.json",lambda rows:rows[0]["assignments"][0].update(author_index=-987654321))
    first_assignment=json.loads((baseline/"r_build/complete_author_assignments.json").read_text())[0]
    first_graph=json.loads((package/first_assignment["input_path"]).read_bytes())[1]["graphJSON"][1]
    addresses=first_graph["sortedNodeAddresses"]
    known_object=next(e["dstIndex"] for e in first_graph["edges"] if e["address"][2]=="AUTHORS"
        and addresses[e["dstIndex"]][2] in {"ISSUE","PULL","REVIEW","COMMENT","COMMIT"})
    def known_author_override(rows):
        rows[0]["assignments"].append({"object_index":known_object,"object_address":addresses[known_object],"author_index":None,"author_address":"EXTERNAL"})
    bad_certificate("attempted_known_author_override","R","complete_author_assignments.json",known_author_override)
    bad_certificate("incomplete_vertex_cover","R","matching_vertex_cover_certificates.json",bad_cover)
    bad_certificate("missing_author_assignment","R","complete_author_assignments.json",lambda rows:rows[0]["assignments"].pop())
    bad_certificate("false_input_identity","R","matching_vertex_cover_certificates.json",lambda rows:rows[0].update(input_path="science/inputs/graphs/not_the_input.json"))
    def drop_branch(rows):next(r for r in rows if r["model"]=="T" and len(r["branches"])==38)["branches"].pop()
    bad_certificate("omitted_T_branch","TP","all_matching_cover_certificates.json",drop_branch)
    def reuse_fixed(rows):
        b=next(r for r in rows if r["model"]=="T" and len(r["branches"])==38)["branches"][1]
        b["matching"].append({"object_index":b["fixed_object_indices"][0],"account_index":b["fixed_account_index"]})
    bad_certificate("reused_fixed_bundle_resource","TP","all_matching_cover_certificates.json",reuse_fixed)
    def corrupt_bundle(rows):next(r for r in rows if r["model"]=="T" and len(r["branches"])==38)["branches"][1]["fixed_object_indices"].pop()
    bad_certificate("incomplete_fixed_bundle","TP","all_matching_cover_certificates.json",corrupt_bundle)
    # Preserve legal matching/assignment domains while replacing one positive
    # pair with an unused account whose persistent DEV role forbids +1 gain.
    label="nonpositive_matching_pair";parent=out/"negative"/label;certdir=parent/"certificates"
    shutil.copytree(baseline/"r_build",certdir)
    certfile=certdir/"matching_vertex_cover_certificates.json";certrows=json.loads(certfile.read_text())
    assignfile=certdir/"complete_author_assignments.json";assignrows=json.loads(assignfile.read_text())
    profiles=json.loads((baseline/"r_verify/independently_replayed_account_profiles.json").read_text())[0]
    used={e["account_index"] for e in certrows[0]["matching"]}
    invalid=next(a for a in profiles["accounts"] if "DEV" in a["anchor_roles"] and a["account_index"] not in used)
    pair=certrows[0]["matching"][0];pair["account_index"]=invalid["account_index"]
    assigned=next(e for e in assignrows[0]["assignments"] if e["object_index"]==pair["object_index"])
    assigned.update(author_index=invalid["account_index"],author_address=invalid["account_address"])
    certfile.write_text(json.dumps(certrows));assignfile.write_text(json.dumps(assignrows))
    execute(label,MODULE/"verify_r.py",package,parent/"verification",certdir,expect_success=False)
    # A known BOT is a fixed other-author witness, not an eligible T/P recipient.
    bot_target=None
    for rel in before:
        if not rel.startswith("science/inputs/graphs/"):continue
        g=json.loads((package/rel).read_bytes())[1]["graphJSON"][1];addr=g["sortedNodeAddresses"]
        bots=[n["index"] for n in g["nodes"] if addr[n["index"]][:4]==["sourcecred","github","USERLIKE","BOT"]]
        if bots:
            row=next(r for r in json.loads((baseline/"tp_build/all_branch_author_assignments.json").read_text()) if r["file"]==Path(rel).name)
            if row["branches"][0]["assignments"]:bot_target=(Path(rel).name,bots[0],addr[bots[0]]);break
    assert bot_target is not None
    def bot_author(rows):
        file,index,address=bot_target;r=next(r for r in rows if r["file"]==file and r["model"]=="T")
        r["branches"][0]["assignments"][0].update(author_index=index,author_address=address)
    bad_certificate("BOT_internal_recipient","TP","all_branch_author_assignments.json",bot_author)
    for s in scripts:
        cert=baseline/("r_build" if s=="verify_r.py" else "tp_build") if s.startswith("verify_") else None
        execute("optimized_"+s,MODULE/s,package,out/"negative"/("optimized_"+s),cert,expect_success=False,extra_python=("-O",))
    # Full byte copies precede input corruption; never chmod/write a hard link.
    bad_package=out/"bad_input_copy"
    shutil.copytree(relocated,bad_package)
    first=next(rel for rel in before if rel.startswith("science/inputs/graphs/"))
    bad_file=bad_package/first
    assert (bad_file.stat().st_dev,bad_file.stat().st_ino)!=(before[first]["device"],before[first]["inode"])
    bad_file.chmod(0o644)
    with bad_file.open('r+b') as f:
        first_byte=f.read(1);f.seek(0);f.write(bytes([first_byte[0]^1]))
    bad=execute("corrupted_input",MODULE/"build_r.py",bad_package,out/"negative/corrupted_input",expect_success=False)
    assert "Pinned input length/hash mismatch" in bad.stderr
    bad_file.parent.chmod(0o755);bad_file.unlink()
    missing=execute("missing_input",MODULE/"build_tp.py",bad_package,out/"negative/missing_input",expect_success=False)
    assert "FileNotFoundError" in missing.stderr
    nonempty=out/"negative/nonempty_output";nonempty.mkdir(parents=True);(nonempty/"keep.txt").write_text("preserve")
    execute("nonempty_output",MODULE/"build_r.py",package,nonempty,expect_success=False)
    assert (nonempty/"keep.txt").read_text()=="preserve"
    execute("output_inside_package",MODULE/"build_r.py",package,package/"forbidden_output",expect_success=False)
    assert not (package/"forbidden_output").exists()
    assert before==input_snapshot(package)
    assert source_hashes=={s:digest(MODULE/s) for s in scripts}
    (out/"ACTUAL_COMMANDS.json").write_text(json.dumps(logs,indent=2)+"\n")
    summary={"status":"all portability, regression, fixture, access-isolation and rejection checks passed",
        "input_paths_unchanged":103,"graph_paths_required_by_runtime":100,"reference_csv_required_by_runtime":0,
        "standalone_program_hashes":source_hashes,"baseline_scientific_payload_checks":baseline_regression,
        "relocated_scientific_payload_checks":relocation_regression,"relocation_read_only_source_tree_unchanged":True,
        "restricted_access_runs":audit_reads,"negative_tests":failure_results,
        "scientific_fixture_programs":3,"python_version":list(sys.version_info[:3]),
        "scope":"R/T/P REP-COM endpoints only; no ranking-status or manuscript changes"}
    (out/"ACCEPTANCE.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in summary.items() if k not in {"baseline_scientific_payload_checks","relocated_scientific_payload_checks","negative_tests"}},indent=2))


if __name__=="__main__":main()
