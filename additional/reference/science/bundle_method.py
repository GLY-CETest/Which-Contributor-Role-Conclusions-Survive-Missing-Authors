"""New bundle-stage composition; keeps upper-endpoint proof separate from min F.

No CLI/IO. Existing prior audits/oracles are read-only inputs. No oracle is run.
"""
import time
import bundle_compiler
import bundle_checker
import bundle_packing

QUERY='REP_only_gt_COM_only'


def require(ok,detail):
    if not ok: raise ValueError(detail)


def compute(view,raw,model,prior_audit,prior_typed,prior_oracle,deadline,
            max_nodes=50000,checkpoint=lambda:None,clock=time.monotonic):
    checkpoint()
    timings={}
    require(prior_typed['status']=='verified_typed_bound','Bundle requires accepted typed input')
    began=clock()
    problem=bundle_compiler.compile_families(view,model,prior_audit['anchor_profiles'],checkpoint)
    timings['complete_family_compilation_seconds']=clock()-began
    began=clock()
    independent_family=bundle_checker.verify_family(raw,model,problem,checkpoint)
    timings['independent_family_regeneration_seconds']=clock()-began
    anchor=prior_audit['queries'][QUERY]['anchor']
    require(anchor==problem['anchor_F'],'Bundle objective anchor mismatch')
    checkpoint()
    # The search only gets half the then-remaining phase budget. Certificate
    # checking and raw replay must finish within the same hard outer deadline.
    search_seconds=max(0.0,(deadline-clock())/2)
    began=clock()
    packing=bundle_packing.solve(problem['families'],time_limit=search_seconds,max_nodes=max_nodes)
    timings['packing_search_seconds']=clock()-began
    checkpoint()
    began=clock()
    certificate=bundle_packing.verify_certificate(problem['families'],packing)
    timings['packing_certificate_verification_seconds']=clock()-began
    checkpoint()
    chosen=[(r['recipient'],r['bundle']) for r in packing['selection']]
    began=clock()
    replay=bundle_checker.replay_selected(raw,model,problem,chosen)
    timings['complete_raw_witness_replay_seconds']=clock()-began
    checkpoint()
    lower,prior_upper=prior_typed['lower'],prior_typed['upper']
    witness=replay['F']
    safe_upper=min(prior_upper,anchor+certificate['upper'])
    require(lower<=anchor<=witness<=safe_upper,'Bundle bound/witness contradicts prior safe interval')
    endpoint_exact=packing['exact']
    if endpoint_exact: require(witness==safe_upper,'Completed packing endpoint disagrees with prior bound')
    oracle_checked=prior_oracle.get('status')=='complete' and prior_oracle.get('exact') is True
    endpoint=prior_oracle['extrema'][QUERY] if oracle_checked else None
    if oracle_checked:
        require(witness<=endpoint['max']<=safe_upper,'Bundle contradicts independent complete raw oracle')
        require(lower<=endpoint['min'],'Prior lower bound contradicted by stored oracle')
        if endpoint_exact: require(witness==endpoint['max'],'Exact upper disagrees with raw oracle')
    classification='universal_true' if safe_upper<0 else 'universal_false' if lower>=0 else 'unresolved'
    before=prior_typed['classification']
    prior_attained=anchor==prior_upper or (oracle_checked and endpoint['max']==prior_upper)
    has_negative=anchor<0 or (oracle_checked and endpoint['min']<0)
    has_nonnegative=witness>=0 or anchor>=0 or (oracle_checked and endpoint['max']>=0)
    result={'status':'verified_bundle_result','query':QUERY,'anchor_F':anchor,
        'lower':lower,'upper':safe_upper,'prior_typed_upper':prior_upper,
        'classification':classification,
        'new_universal_classification':before=='unresolved' and classification!='unresolved',
        'upper_tightened':safe_upper<prior_upper,
        'tightened_without_new_classification':safe_upper<prior_upper and before==classification,
        'upper_endpoint_lower':witness,'upper_endpoint_upper':safe_upper,
        'upper_endpoint_exact':endpoint_exact,'search_complete':packing['exact'],
        'interval_exact':False,'minimization_status':'not_optimized; retains prior L1/typed lower',
        'attains_prior_safe_upper':witness==prior_upper,
        'prior_upper_already_attained':bool(prior_attained),
        'new_upper_attainment_evidence':endpoint_exact and not prior_attained,
        'existing_oracle_complete_checked':oracle_checked,
        'upper_matches_existing_oracle_max':oracle_checked and safe_upper==endpoint['max'],
        'new_upper_sharpness_over_typed':oracle_checked and prior_upper>endpoint['max'] and safe_upper==endpoint['max'],
        'counterexample_to_universal_REP_gt_COM':witness>=0,
        'both_truth_values_have_witnesses':has_negative and has_nonnegative,
        'new_oracle_assignments':0,
        'family_count':problem['family_count'],
        'multi_bundle_recipients':problem['multi_bundle_recipients'],
        'family_sha256':packing['family_sha256'],
        'packing_status':packing['status'],'packing_stats':packing['stats'],'phase_timings_seconds':timings,
        'independent_family_check':independent_family,'packing_certificate_check':certificate}
    checkpoint()
    return {'result':result,'problem':problem,'packing':packing,'replay':replay}
