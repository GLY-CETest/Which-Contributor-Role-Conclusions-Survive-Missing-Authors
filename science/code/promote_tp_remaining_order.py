#!/usr/bin/env python3
"""Bind fresh T/P ranking replay and independently checked resource evidence.

No raw graph evaluation or optimization here. Only pair (5,63)'s current bound
changes; T becomes certified, P stays unresolved. Prior rows/witnesses are kept.
"""
from collections import Counter
from pathlib import Path
import argparse
import copy
import hashlib
import json

PAIRS=((32,2),(2,16),(16,48),(48,34),(34,1),(1,50),(50,18),(18,5),(5,63))
BASE='science/reference/baseline/ebce_next_20261010/ranking_sensitivity'
FRESH='majority/historical/fresh/baseline_TP'
STATUSES=('strict_order_certified','reversal_attained','source_order_absent_at_alternative_anchor','unresolved')

def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def sha(p): return sha_bytes(p.read_bytes())
def read(p): return json.loads(p.read_bytes())
def inside_file(root,relative):
    p=root/relative;resolved=p.resolve(strict=True)
    require(resolved.is_relative_to(root) and resolved.is_file(),'Input resolves outside declared root: '+str(relative))
    return p
def source(root,path,blob,selector):
    require(root in ('package','run') and not Path(path).is_absolute() and '..' not in Path(path).parts,'Unsafe provenance path')
    return {'root':root,'path':path,'sha256':sha_bytes(blob),'selector':selector}

def baseline(model,legacy_blob,witness_blob,fresh_blob):
    """Pure fresh-evidence binder; the figure's stored seeds are never read."""
    require(model in ('T','P'),'Wrong model')
    legacy=json.loads(legacy_blob);witnesses=json.loads(witness_blob);fresh=json.loads(fresh_blob)
    require(tuple((r['A'],r['B']) for r in legacy)==PAIRS,'Wrong legacy row coverage/order')
    require(tuple((r['A'],r['B']) for r in fresh['adjacent_results'])==PAIRS,'Wrong fresh row coverage/order')
    require(fresh['model']==model and fresh['graphs']==100 and fresh['population']==28324,'Wrong fresh model/domain')
    require(fresh['pair_bounds_verified']==620 and fresh['full_assignments_replayed']==900,'Incomplete fresh baseline verification')
    require(fresh['independent_set_valued_anchors_and_envelopes_match'] and fresh['top3_membership_certified'],'Baseline not independently verified')
    require(tuple((r['A'],r['B']) for r in witnesses)==PAIRS,'Wrong legacy assignment coverage/order')
    rows=[]
    for old,observed,assignment in zip(legacy,fresh['adjacent_results'],witnesses):
        require(observed=={k:old[k] for k in observed},'Fresh baseline differs from retained reference')
        require(set(observed)=={'A','B','A0','B0','attained_A','attained_B','budget','reporting_status'},'Unexpected fresh adjacent schema')
        status=observed['reporting_status'];require(status in STATUSES,'Unsupported baseline classification')
        own=old['A0']>old['B0'];require(old['original_order_at_own_anchor']==own,'Anchor-order mismatch')
        expected='source_order_absent_at_alternative_anchor' if not own else 'strict_order_certified' if old['upper_B_minus_A']<0 else 'reversal_attained' if old['attained_B']>old['attained_A'] else 'unresolved'
        require(status==expected,'Classification does not match bound/witness/anchor')
        require(sum(x['A'] for x in assignment['witnesses'])==old['attained_A'] and sum(x['B'] for x in assignment['witnesses'])==old['attained_B'],'Legacy witness count mismatch')
        require(sum(u!=-1 for x in assignment['witnesses'] for u in x['assignments'].values())==old['budget'],'Legacy witness budget mismatch')
        match={'match':{'A':old['A'],'B':old['B']}}
        ref=source('package',f'{BASE}/{model}/source_order_reporting.json',legacy_blob,match)
        verification=source('run',f'{FRESH}/{model}_VERIFICATION.json',fresh_blob,{'field':'adjacent_results',**match})
        witness=source('package',f'{BASE}/{model}/top10_order_witnesses.json',witness_blob,{'field':'witnesses',**match})
        row=copy.deepcopy(old)
        row.update(schema_version=3,model=model,status=status,current_status=status,reporting_status=status,
            legacy=copy.deepcopy(old),legacy_source=ref,fresh_baseline_verification=verification,
            evidence_origin='current_pipeline_verified_reference',summary_builder_performs_raw_graph_evaluation=False,
            minimum_ranking_budget_claimed=False,
            current_bound={'method':'independently_replayed_role_envelope_bound','upper_B_minus_A':old['upper_B_minus_A'],'sharpness_claimed':False,'source':ref,'independent_verification':verification},
            current_witness={'construction':'retained_complete_assignment_freshly_replayed','attained_A':old['attained_A'],'attained_B':old['attained_B'],'budget':old['budget'],'budget_kind':'sufficient','source':ref,'complete_assignment_source':witness,'independent_verification':verification},
            decisive_evidence='current_bound' if status=='strict_order_certified' else 'current_witness' if status=='reversal_attained' else 'anchor' if not own else None)
        rows.append(row)
    return rows

def promote(model,before,summary,verification,summary_blob,verification_blob,certificate_blob):
    require(summary['analysis_id']=='tp_remaining_order_5_63_six_resource_v1' and summary['target']=={'A':5,'B':63,'objective':'H_all6-H_DEV_MER'},'Wrong resource target')
    require(summary['input_count']==103 and summary['model_graph_rows']==200 and summary['subset_bound_count']==12600,'Wrong resource scope')
    require(verification['decision']=='PASS' and verification['model_graph_rows']==200 and verification['subset_bounds_bound']==12600,'Resource verification missing')
    require(summary['certificate_sha256']==sha_bytes(certificate_blob)==verification['certificate_sha256'],'Certificate hash mismatch')
    require(verification['summary_sha256']==sha_bytes(summary_blob),'Verified summary hash mismatch')
    require(verification['input_hashes_before_after_equal'] and verification['input_files_checked']==103,'Input integrity not verified')
    require(verification['all_candidate_sets_and_required_OR_pools_bound'] and verification['selected_resource_charged_free_lists_bound'],'Incomplete resource verification')
    require(not verification['exact_endpoint_claimed'] and not verification['minimum_budget_claimed'],'Unexpected stronger verification claim')
    s=summary['models'][model];v=verification['totals'][model]
    require(all(s[k]==value for k,value in v.items()),'Independent model totals differ')
    require(not any(s[k] for k in ('sharpness_claimed','minimum_budget_claimed','family_expansion_permitted')),'Unexpected stronger resource claim')
    expected=(-296,203,-93,473,177,'CERTIFIED_STRICT_NONREVERSAL') if model=='T' else (-256,266,10,458,202,'UNKNOWN_FIXED_FAMILY_STOP')
    require((s['anchor_F'],s['positive_gain_upper'],s['full_domain_F_upper'],s['anchor_DEV_MER'],s['anchor_all6'],verification['model_status'][model])==expected,'Different result from the declared bounded study')
    require(s['status']==('STRICT_ORDER_BOUND_PENDING_AUDIT' if model=='T' else 'UNKNOWN'),'Unexpected producer status')
    require(tuple((r['A'],r['B']) for r in before)==PAIRS,'Wrong baseline pair order')
    rows=copy.deepcopy(before);r=rows[-1]
    require((r['A0'],r['B0'])==(s['anchor_DEV_MER'],s['anchor_all6']) and r['current_status']=='unresolved','Target baseline is not the expected unresolved anchor')
    r['prior_current_evidence']={k:copy.deepcopy(r[k]) for k in ('status','current_status','reporting_status','current_bound','current_witness','attained_A','attained_B','budget','upper_B_minus_A','evidence_origin','decisive_evidence')}
    upper=s['full_domain_F_upper'];status='strict_order_certified' if upper<0 else 'unresolved'
    r.update(current_status=status,status=status,reporting_status=status,upper_B_minus_A=upper,
             decisive_evidence='current_bound' if upper<0 else None,evidence_origin='current_pipeline_evidence',
             resource_family_stopped=True,resource_result_is_reversal_witness=False,
             exact_endpoint_claimed=False,minimum_ranking_budget_claimed=False)
    r['current_bound']={'method':'six_type_necessary_resource_subset_capacity','upper_B_minus_A':upper,'sharpness_claimed':False,
       'resource_classes':summary['resource_classes'],'subsets_per_graph':63,
       'source':source('run','tp_remaining_order/SUMMARY.json',summary_blob,f'models.{model}.full_domain_F_upper'),
       'independent_verification':source('run','tp_remaining_order_check/VERIFICATION.json',verification_blob,f'totals.{model}.full_domain_F_upper'),
       'full_certificate':source('run','tp_remaining_order/CERTIFICATE.json',certificate_blob,{'field':'rows','match':{'model':model}})}
    require(rows[:-1]==before[:-1],'An unrelated T/P row changed')
    require(r['current_witness']==before[-1]['current_witness'] and all(r[k]==before[-1][k] for k in ('attained_A','attained_B','budget','legacy')),'A prior witness or legacy row changed')
    require(model!='P' or (status=='unresolved' and r['attained_B']<r['attained_A'] and upper>=0),'UNKNOWN must not become reversal')
    return rows

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--package-root',type=Path,required=True);ap.add_argument('--run-root',type=Path,required=True);a=ap.parse_args()
    require(__debug__,'Assertions required')
    root,run=a.package_root.resolve(),a.run_root.resolve()
    require(root.is_dir() and run.is_dir() and not run.is_relative_to(root),'Distinct package and run roots required')
    ranking=run/'ranking';require(ranking.is_dir() and ranking.resolve().is_relative_to(run),'Missing/outside ranking stage')
    targets=[ranking/f'{prefix}_{m}_ADJACENT_NINE.json' for m in 'TP' for prefix in ('PRE_RESOURCE','CURRENT')]
    receipt_path=ranking/'TP_RESOURCE_PROMOTION.json'
    require(all(not p.exists() and not p.is_symlink() and p.resolve().is_relative_to(run) for p in targets+[receipt_path]),'Promotion output exists or resolves outside run; refusing overwrite')
    rpath=inside_file(run,'ranking/CURRENT_R_ADJACENT_NINE.json');r_before=rpath.read_bytes()
    r_receipt=read(inside_file(run,'ranking/RESOURCE_PROMOTION.json'))
    require(r_receipt['status']=='passed' and r_receipt['current_summary_sha256']==sha_bytes(r_before),'Prior R promotion receipt mismatch')
    require(Counter(r['current_status'] for r in json.loads(r_before))=={'strict_order_certified':4,'reversal_attained':5},'Prior R promotion must have completed')
    sp=inside_file(run,'tp_remaining_order/SUMMARY.json');vp=inside_file(run,'tp_remaining_order_check/VERIFICATION.json');cp=inside_file(run,'tp_remaining_order/CERTIFICATE.json')
    sb,vb,cb=sp.read_bytes(),vp.read_bytes(),cp.read_bytes();s,v=json.loads(sb),json.loads(vb)
    require(v['verifier_sha256']==sha(inside_file(root,'science/tp_remaining_order/verify.py')),'Verifier source mismatch')
    pinhash=sha(inside_file(root,'EXPECTED_SCIENTIFIC_INPUTS.json'));require(s['input_manifest_sha256']==pinhash==v['input_manifest_sha256'],'Scientific input identity mismatch')
    pins=read(root/'EXPECTED_SCIENTIFIC_INPUTS.json')['files']
    expected_graph_hashes={str(int(Path(rel).name.split('__')[0])):pin['sha256'] for rel,pin in pins.items() if rel.startswith('science/inputs/graphs/')}
    require(len(expected_graph_hashes)==100,'Wrong original graph coverage')
    outputs={};baseline_sources={}
    for m in 'TP':
        lp=inside_file(root,f'{BASE}/{m}/source_order_reporting.json');wp=inside_file(root,f'{BASE}/{m}/top10_order_witnesses.json');fp=inside_file(run,f'{FRESH}/{m}_VERIFICATION.json')
        lb,wb,fb=lp.read_bytes(),wp.read_bytes(),fp.read_bytes()
        require(json.loads(fb)['source_hashes']==expected_graph_hashes,'Fresh baseline graph hashes differ')
        before=baseline(m,lb,wb,fb);after=promote(m,before,s,v,sb,vb,cb)
        outputs[f'PRE_RESOURCE_{m}_ADJACENT_NINE.json']=before;outputs[f'CURRENT_{m}_ADJACENT_NINE.json']=after
        baseline_sources[m]={'reference':source('package',lp.relative_to(root).as_posix(),lb,'all rows'),'complete_assignments':source('package',wp.relative_to(root).as_posix(),wb,'all witnesses'),'fresh_verification':source('run',fp.relative_to(run).as_posix(),fb,'adjacent_results')}
    require(rpath.read_bytes()==r_before,'R result changed')
    encoded={name:(json.dumps(rows,indent=2,ensure_ascii=False)+'\n').encode('utf-8') for name,rows in outputs.items()}
    receipt={'status':'passed','raw_graph_evaluation_performed':False,'only_updated_bound_pair':[5,63],
       'only_status_change':{'model':'T','pair':[5,63],'from':'unresolved','to':'strict_order_certified'},
       'P_remains_UNKNOWN':True,'P_positive_upper_is_not_reversal':True,'other_eight_rows_per_model_unchanged':True,
       'all_legacy_rows_and_existing_witnesses_preserved':True,'R_summary_unchanged_sha256':sha_bytes(r_before),
       'baseline_sources':baseline_sources,
       'resource_summary_sha256':sha_bytes(sb),'resource_certificate_sha256':sha_bytes(cb),'independent_verification_sha256':sha_bytes(vb),
       'producer_sha256':sha(inside_file(root,'science/tp_remaining_order/produce.py')),'verifier_sha256':sha(inside_file(root,'science/tp_remaining_order/verify.py')),
       'promotion_source_sha256':sha(Path(__file__)),
       'summary_hashes':{name:sha_bytes(blob) for name,blob in encoded.items()},
       'status_counts':{m:dict(Counter(r['current_status'] for r in outputs[f'CURRENT_{m}_ADJACENT_NINE.json'])) for m in 'TP'},
       'sharpness_claimed':False,'minimum_ranking_budget_claimed':False}
    require(receipt['status_counts']['T']=={'strict_order_certified':4,'reversal_attained':3,'source_order_absent_at_alternative_anchor':1,'unresolved':1},'Unexpected T reporting counts')
    require(receipt['status_counts']['P']=={'strict_order_certified':3,'reversal_attained':2,'source_order_absent_at_alternative_anchor':2,'unresolved':2},'Unexpected P reporting counts')
    require(sp.read_bytes()==sb and vp.read_bytes()==vb and cp.read_bytes()==cb and rpath.read_bytes()==r_before,'Evidence changed during promotion')
    for name,blob in encoded.items():(ranking/name).write_bytes(blob)
    receipt_path.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
