"""C-only composition of unchanged scientific kernels on explicit masked views.

Pure functions, no files/holdouts/cache. Resource and approval supervision live
in c_method_runner. Oracle traversal is shared by all three fixed queries.
"""
import independent_raw,minimal_methods,typed_bounds,typed_checker

QUERIES=('strict_single_role_majority','CHE_only_gt_REP_only','REP_only_gt_COM_only')
ROLE_BITS={'DEV':1,'REP':2,'MER':4,'REV':8,'COM':16,'CHE':32}
def require(ok,why):
    if not ok:raise ValueError(why)
def observe(view,model,audit,assignment,profiles,values,typed=None):
    produced=view.evaluate(model,assignment)
    expected={u:sum(ROLE_BITS[name] for name in roles) for u,roles in profiles.items()}
    require(produced==expected,'Masked production/raw profile disagreement')
    require(minimal_methods.objectives(produced)==values,'Masked production/raw objective disagreement')
    for u,mask in produced.items():
        require(audit['floor_profiles'][u]&~mask==0 and mask&~audit['ceiling_profiles'][u]==0,'Masked envelope violated')
    for q,value in values.items():
        for layer in ('L0','L1'):
            b=audit['queries'][q][layer];require(b['lower']<=value<=b['upper'],'Masked simple bound violated')
    if typed and typed['status']=='verified_typed_bound':
        require(typed['lower']<=values['REP_only_gt_COM_only']<=typed['upper'],'Masked typed bound violated')
def simple(view,raw,model,original_gate,checkpoint=lambda:None):
    checkpoint();require(model in ('R','T','P'),'Unknown model')
    require(tuple(view.missing)==tuple(raw.missing),'Masked missing-domain disagreement')
    require(set(view.population(model))==set(raw.population(model)),'Masked fixed population disagreement')
    audit=minimal_methods.audit_simple(view,model);checkpoint()
    anchor={o:-1 for o in raw.missing};profiles=raw.evaluate(model,anchor)
    observe(view,model,audit,anchor,profiles,independent_raw.scores(profiles))
    supplies={kind:sum(view.kinds[o]==kind for o in view.missing) for kind in ('COMMENT','COMMIT','ISSUE','PULL','REVIEW')}
    raw_supplies={kind:sum(raw.kind[o]==kind for o in raw.missing) for kind in supplies}
    require(supplies==raw_supplies,'Masked supply disagreement')
    typed=typed_bounds.compute(audit,supplies,original_gate)
    receipt=typed_checker.verify(typed,audit,supplies,{'status':'not_run_yet','exact':False})
    if typed['status']!='pending_review':typed['status']='verified_typed_bound'
    for row in audit['queries'].values():
        for layer in ('L0','L1'):row[layer]['status']='masked_anchor_independently_replayed'
    checkpoint()
    return {'status':'verified_simple','audit':audit,'anchor_assignment':anchor,'anchor_replay':'pass',
        'typed':typed,'typed_checker':receipt,'masked_supplies':supplies,'original_exact_input_gate':original_gate,
        'cache_state':'none; original-source fixed-U reconstruction per job/pass'}
def oracle(view,raw,model,simple_record,seconds,checkpoint=lambda:None):
    """Uniform 80% soft enumeration reservation; hard outer budget remains binding."""
    require(seconds>0,'No oracle time remains')
    audit=simple_record['audit'];typed=simple_record['typed']
    def observer(a,p,v):
        checkpoint();observe(view,model,audit,a,p,v,typed)
    result=independent_raw.enumerate_oracle(raw,model,seconds=seconds*0.8,limit=200000,observe=observer)
    # Only a normally returned candidate can be replayed in the reserved time.
    # A hard phase interruption is handled by runner as no accepted oracle claims.
    result['query_evidence']={}
    for q,extreme in result.get('extrema',result.get('observed_extrema',{})).items():
        for direction in ('min','max'):
            checkpoint();assignment=extreme[direction+'_assignment'];profiles=raw.evaluate(model,assignment)
            values=independent_raw.scores(profiles)
            require(values[q]==extreme[direction],'Masked oracle endpoint replay disagreement')
            observe(view,model,audit,assignment,profiles,values,typed)
        lo,hi=extreme['min'],extreme['max']
        varied=lo<=0<hi if q=='strict_single_role_majority' else lo<0<=hi
        classification=minimal_methods.label(q,lo,hi) if result['exact'] else 'unresolved'
        result['query_evidence'][q]={'both_boolean_answers_witnessed':varied,
            'classification':'variable' if varied else classification,'exact_interval':result['exact'],
            'complete_raw_endpoint_replay':'pass'}
    result['enumeration_fraction_of_available_phase']=0.8
    result['new_assignments_shared_by_three_queries']=result.get('assignments_checked',0)
    checkpoint();return result

def check_bundle_against_partial(result,oracle_record):
    """Retained partial witnesses constrain later safe bounds, without exactness."""
    q='REP_only_gt_COM_only';extreme=oracle_record.get('observed_extrema',{}).get(q)
    if extreme is None:return {'status':'not_applicable_no_accepted_partial_extrema'}
    evidence=oracle_record.get('query_evidence',{}).get(q,{})
    require(evidence.get('complete_raw_endpoint_replay')=='pass','Unreplayed partial oracle cannot constrain accepted claims')
    require(result['lower']<=extreme['min']<=extreme['max']<=result['upper'],'Bundle safe interval contradicts partial raw witness')
    if result['upper_endpoint_exact']:
        require(extreme['max']<=result['upper_endpoint_lower'],'Exact bundle maximum contradicts partial raw witness')
    negative=result['anchor_F']<0 or extreme['min']<0
    nonnegative=result['upper_endpoint_lower']>=0 or extreme['max']>=0
    return {'status':'pass','observed_min':extreme['min'],'observed_max':extreme['max'],
        'retained_attainable_max_lower':max(extreme['max'],result['upper_endpoint_lower']),
        'both_truth_values_from_all_saved_witnesses':negative and nonnegative,
        'partial_oracle_not_exact':True}


def augment_bundle_evidence(result,oracle_record):
    """C-specific increment labels deduplicate ALL accepted oracle witnesses.

    Legacy N-kernel endpoint fields remain intact, but are not C increment labels.
    In particular a partial oracle may already attain the prior safe upper bound.
    """
    out=dict(result)
    partial=check_bundle_against_partial(out,oracle_record)
    q='REP_only_gt_COM_only'
    prior_dual=oracle_record.get('query_evidence',{}).get(q,{}).get('both_boolean_answers_witnessed',False)
    prior_attained=out['prior_upper_already_attained']
    if partial['status']=='pass':
        prior_attained=prior_attained or partial['observed_max']==out['prior_typed_upper']
    all_dual=out['both_truth_values_have_witnesses'] or partial.get('both_truth_values_from_all_saved_witnesses',False)
    out.update(C_partial_oracle_crosscheck=partial,
        both_truth_values_all_saved_witnesses=all_dual,
        C_prior_upper_already_attained_all_saved=bool(prior_attained),
        C_new_upper_attainment_evidence=out['upper_endpoint_exact'] and not prior_attained,
        C_prior_both_truth_values_witnessed=prior_dual,
        C_new_variable_over_saved_oracle=all_dual and not prior_dual,
        C_increment_policy='Use C_ fields for increments; legacy N-kernel fields ignore partial oracle')
    return out
