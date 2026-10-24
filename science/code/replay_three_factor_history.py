#!/usr/bin/env python3
"""Offline replay of the recovered post-hoc eight-candidate generator.
Only adaptation: suppress controlled trace file export and rebind paths.
Numerical summaries are compared fieldwise; no historical CSV recovery claimed.
"""
from pathlib import Path
import argparse, csv, datetime, hashlib, importlib.util, json, shutil, sys, time
sys.dont_write_bytecode=True
ORIGINAL_SHA='aeb3befd623a8f83717e104fd6dfcce8aa89301f9d6189be10b26918f4ebab5b'
TRACE_LINE=" (BASE/'reconstructed_trace_controlled.json').write_text(json.dumps(traces,separators=(',',':'))+'\\n')"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--graphs',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();package=a.package.resolve();out=a.out.resolve();graphs=(a.graphs or package/'inputs/graphs').resolve()
    if sys.version_info<(3,10) or not __debug__:ap.error('Python >=3.10 with assertions enabled required')
    if out.exists() or out==package or package in out.parents:ap.error('Require nonexistent output directory outside package')
    history=package/'reference/candidate_history';original=history/'diagnose_external_graph_3factors.py'
    if sha(original)!=ORIGINAL_SHA:raise ValueError('Historical generator hash mismatch')
    manifest=json.loads((package/'INPUT_GRAPHS.json').read_text())['graphs']
    assert len(manifest)==100 and len(list(graphs.glob('*.json')))==100
    for row in manifest:
        p=graphs/Path(row['relative_path']).name
        assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
    expected_path=history/'DIAGNOSIS_3FACTORS_RESULTS.json';expected=json.loads(expected_path.read_text())
    assert sha(expected_path)=='89a80aaa84370d5d838dc6574f0dc4e414ebc88508a4095b05778383527bd589'
    for n,digest in [('repo_information.csv','b4de4bd77b565a1ed03ef746eb3e86ff0aee7a4af403f06baa4a3fe57a5415c6'),('groups_information.csv','2ccaa12218875063691a15048a37ebd4d453c4d4e6ffe71921ac2854a1aab7f7')]:
        assert sha(package/'reference/candidates/analysis'/n)==digest
    source=original.read_text();assert source.count(TRACE_LINE)==1
    adapted=source.replace(TRACE_LINE,' # Controlled per-account trace export disabled for this offline replay.')
    out.mkdir(parents=True);base=out/'runtime/checkpoint/work/native22/transfer_research';src=out/'runtime/checkpoint/work/bridge12/general_result/noncoding_roles_public'
    base.mkdir(parents=True);(src/'graphs').mkdir(parents=True)
    shutil.copytree(package/'reference/candidates/analysis',src/'analysis')
    for p in graphs.glob('*.json'):shutil.copy2(p,src/'graphs'/p.name)
    adapter=base/'diagnose_external_graph_3factors_adapter.py';adapter.write_text(adapted)
    spec=importlib.util.spec_from_file_location('three_factor_history_adapter',adapter);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.BASE=base;module.SRC=src;start=time.time();module.main()
    actual=json.loads((base/'DIAGNOSIS_RESULTS.json').read_text())
    assert actual['variants']==expected['variants']
    assert actual['scope']==expected['scope'] and actual['source_repo_commit']==expected['source_repo_commit']
    assert len(actual['variants'])==8 and max(x['passing'] for x in actual['variants'])==1150 and max(x['exact_group_repositories'] for x in actual['variants'])==88
    assert not list(out.rglob('reconstructed_trace_controlled.json'))
    fresh=out/'fresh';fresh.mkdir()
    for name in ['variant_comparisons.csv','variant_groups.csv','DIAGNOSIS_RESULTS.json']:shutil.copy2(base/name,fresh/name)
    with (fresh/'variant_comparisons.csv').open() as f: quantity_rows=sum(1 for _ in csv.DictReader(f))
    with (fresh/'variant_groups.csv').open() as f: histogram_rows=sum(1 for _ in csv.DictReader(f))
    assert (quantity_rows,histogram_rows)==(9600,800)
    receipt={'status':'passed','observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'seconds':round(time.time()-start,3),'graphs':100,'variants':8,'quantity_rows':quantity_rows,'histogram_rows':histogram_rows,'original_generator_sha256':sha(original),'adapter_sha256':sha(adapter),'historical_summary_sha256':sha(expected_path),'all_variant_fields_equal':True,'comparison_excludes':['timestamp_utc','script_sha256'],'adaptation':'exactly one trace-export line disabled; BASE/SRC rebound to fresh local tree','fresh_files':{p.name:sha(p) for p in fresh.iterdir()},'scope':'Current rerun of recovered post-hoc generator. Newly computed CSVs, not recovered historical CSVs. Numerical reproduction does not independently authenticate historical chronology, validate semantics, or recover original upstream extractor.'}
    (out/'THREE_FACTOR_REPLAY_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
