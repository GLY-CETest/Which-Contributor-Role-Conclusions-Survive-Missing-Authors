#!/usr/bin/env python3
"""Run the 16-hypothesis CSV generator with path bindings and no account trace export."""
from pathlib import Path
import argparse, collections, csv, hashlib, importlib.util, json, shutil, sys, time
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with p.open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True);ap.add_argument('--graphs',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    ref=a.package/'reference/candidates';root=a.out/'runtime/checkpoint/work';base=root/'native22/transfer_research';src=root/'bridge12/general_result/noncoding_roles_public'
    base.mkdir(parents=True);(src/'graphs').mkdir(parents=True)
    shutil.copytree(ref/'analysis',src/'analysis')
    for p in a.graphs.glob('*.json'):shutil.copy2(p,src/'graphs'/p.name)
    spec=importlib.util.spec_from_file_location('candidate_generator',ref/'diagnose_external_graph.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    mod.BASE=base;mod.SRC=src;t=time.time();mod.main()
    output={};summary=[]
    for name in ['variant_comparisons.csv','variant_groups.csv']:
        actual=base/name;expected=ref/name
        assert actual.read_bytes()==expected.read_bytes(),name
        shutil.copy2(actual,a.out/name);output[name]={'bytes':actual.stat().st_size,'sha256':sha(actual),'byte_identical_to_reference':True}
    cmp=rows(a.out/'variant_comparisons.csv');group=rows(a.out/'variant_groups.csv')
    assert len(cmp)==19200 and len(group)==1600
    for name in sorted({r['variant'] for r in cmp}):
        cr=[r for r in cmp if r['variant']==name];gr=[r for r in group if r['variant']==name]
        factors=name.split('__');matches=sum(r['match']=='True' for r in cr);hist=sum(r['exact_role_groups_match']=='True' for r in gr)
        assert len(cr)==1200 and len(gr)==100
        summary.append(dict(zip(['variant','account_domain','commit_rule','comment_parent_scope','other_authorship_rule'],[name]+factors),
                            quantity_matches=matches,histogram_matches=hist,histogram_l1=sum(int(r['group_l1_difference']) for r in gr),joint_full_match=matches==1200 and hist==100))
    with (a.out/'candidate_factor_matrix.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    assert (a.out/'candidate_factor_matrix.csv').read_bytes()==(ref/'verified_candidate_factor_matrix.csv').read_bytes()
    assert sum(r['joint_full_match'] for r in summary)==1
    # Literal initial variant is a specific row, independently countable in the full CSV.
    initial='user_only__literal_commit_overlap__other_issue_only__positive_other_witness'
    initial_matches=next(r['quantity_matches'] for r in summary if r['variant']==initial)
    assert initial_matches==867,(initial,initial_matches)
    record={'status':'passed','graphs':100,'variants':16,'quantity_rows':len(cmp),'histogram_rows':len(group),
            'initial_literal_variant':initial,'initial_literal_matches':initial_matches,'outputs':output,
            'joint_full_matches':[r['variant'] for r in summary if r['joint_full_match']],
            'seconds':round(time.time()-t,3),'scope':'post-hoc finite hypotheses after the released endpoints were known; not original extractor recovery, preregistration, or a semantic uniqueness result',
            'trace_export_disabled':True}
    (a.out/'CANDIDATE_REPLAY.json').write_text(json.dumps(record,indent=2)+'\n')
    # The transient tree contains only public graph inputs and the two generated public CSVs.
    shutil.rmtree(a.out/'runtime')
    print(json.dumps(record,indent=2))
if __name__=='__main__':main()
