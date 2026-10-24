"""Build a current nine-order summary from independently checked new evidence.

This is evidence binding, not another raw-graph evaluation or new optimization.
The preceding eight rows and all historical evidence remain unchanged.
"""
from pathlib import Path
import argparse,copy,hashlib,json

def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def source(run,p,selector):
    return {'root':'run','path':p.relative_to(run).as_posix(),'sha256':sha(p),'selector':selector}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--package-root',type=Path,required=True);ap.add_argument('--run-root',type=Path,required=True);a=ap.parse_args()
    root,run=a.package_root.resolve(),a.run_root.resolve()
    require(root.is_dir() and run.is_dir() and root!=run and root not in run.parents,'Distinct package/run roots required')
    target=run/'ranking/CURRENT_R_ADJACENT_NINE.json';prior=run/'ranking/PRE_RESOURCE_R_ADJACENT_NINE.json'
    require(not prior.exists(),'Prior promotion exists; refusing overwrite')
    rows=read(target);before=copy.deepcopy(rows)
    require(len(rows)==9 and (rows[-1]['A'],rows[-1]['B'])==(5,63),'Wrong adjacent-order input')
    sp=run/'remaining_rank/SUMMARY.json';cp=run/'remaining_rank/CERTIFICATE.json';vp=run/'remaining_rank_check/VERIFICATION.json'
    s=read(sp);v=read(vp)
    require(v['status']=='passed' and v['summary']==s,'Independent verification/summary mismatch')
    require(s['status']=='passed' and s['model']=='R' and s['target']=={'A':5,'B':63},'Wrong target')
    require(s['certificate_sha256']==sha(cp),'Certificate hash mismatch')
    require(s['producer_sha256']==sha(root/'science/remaining_rank/produce.py'),'Producer hash mismatch')
    require(v['verifier_sha256']==sha(root/'science/remaining_rank/verify.py'),'Verifier hash mismatch')
    require(s['input_manifest_sha256']==sha(root/'EXPECTED_SCIENTIFIC_INPUTS.json'),'Input pin hash mismatch')
    require(s['graphs']==100 and s['pinned_inputs_checked']==103,'Wrong input scope')
    require(s['full_domain_F_upper']<0 and s['attained_F']<=s['full_domain_F_upper'],'Order is not certified')
    require(not s['sharpness_claimed'] and not s['exact_attainable_interval_claimed'] and not s['minimum_budget_claimed'],'Unexpected stronger endpoint claim')
    require(s['attained_all6']-s['attained_DEV_MER']==s['attained_F'],'Witness counts mismatch')
    r=rows[-1]
    r['prior_current_evidence']={k:copy.deepcopy(r[k]) for k in ('current_status','current_bound','current_witness','attained_A','attained_B','budget','upper_B_minus_A','evidence_origin')}
    r['current_status']=r['status']='strict_order_certified';r['decisive_evidence']='current_bound'
    r['current_bound']={'method':'necessary_resource_subset_capacity','upper_B_minus_A':s['full_domain_F_upper'],'sharpness_claimed':False,'source':source(run,sp,'full_domain_F_upper'),'independent_verification':source(run,vp,'summary.full_domain_F_upper')}
    r['current_witness']={'construction':'fresh_singleton_matching_full_author_replay','attained_A':s['attained_DEV_MER'],'attained_B':s['attained_all6'],'budget':s['matching_gain'],'budget_kind':'sufficient','source':source(run,sp,'attained_F'),'complete_assignment_source':source(run,cp,'graphs[*].complete_assignment'),'independent_verification':source(run,vp,'summary.attained_F')}
    r.update(attained_A=s['attained_DEV_MER'],attained_B=s['attained_all6'],budget=s['matching_gain'],upper_B_minus_A=s['full_domain_F_upper'],evidence_origin='current_pipeline_evidence',maximum_F_bracket={'lower_attained':s['attained_F'],'upper_safe':s['full_domain_F_upper'],'sharp_endpoints_claimed':False,'exact_attainable_interval_claimed':False})
    require(rows[:-1]==before[:-1],'An unrelated row changed')
    prior.write_bytes(target.read_bytes());target.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    receipt={'status':'passed','raw_graph_evaluation_performed':False,'only_changed_pair':[5,63],'other_eight_unchanged':True,'prior_summary_sha256':sha(prior),'current_summary_sha256':sha(target),'verified_summary_sha256':sha(sp),'independent_verification_sha256':sha(vp),'status_counts':{name:sum(x['current_status']==name for x in rows) for name in ('strict_order_certified','reversal_attained','unresolved')}}
    (run/'ranking/RESOURCE_PROMOTION.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
