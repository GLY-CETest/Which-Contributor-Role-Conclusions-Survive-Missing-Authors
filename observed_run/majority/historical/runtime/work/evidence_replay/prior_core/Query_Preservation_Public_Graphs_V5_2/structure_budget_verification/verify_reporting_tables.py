#!/usr/bin/env python3
"""Validate descriptive reporting from independently recomputed rows; stdlib only."""
from pathlib import Path
from collections import Counter
from statistics import median
import csv
import json
import hashlib

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'structure_budget_analysis'
def read(path):
    return json.loads(path.read_text())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def same(a,b,label):
    assert a==b,(label,a,b)

bindings=read(HERE/'INPUT_BINDINGS.json')
for path,digest in bindings.items():
    same(sha(HERE.parent/path),digest,'previously verified input remains bound')
features=read(HERE/'VERIFIED_FEATURES.json')
minimal=read(HERE/'VERIFIED_MINIMUM_BUDGETS.json')
added=read(HERE/'VERIFIED_FOUR_PAIR_ADDITIONS.json')
source_budgets=read(SOURCE/'SENSITIVE_BUDGETS.json')
summary=read(SOURCE/'SUMMARY.json')
reporting=read(SOURCE/'REPORTING_SUMMARY.json')
original_route=read(HERE/'VERIFIED_ORIGINAL_R_ABLATION.json')
same(original_route,reporting['original_R_bound_family'],'original route complete report')
same(summary['projects'],100,'summary projects')
same(summary['model_project_rows'],300,'summary rows')
same(summary['sensitive_model_project_rows'],35,'summary budgets')
for b in source_budgets:
    certificate=read(SOURCE/b['certificate_file'])
    previous=certificate['existing_smallest_budget']['summary']
    mappings={'existing_smallest_budget':'budget','existing_attained_D':'attained_D',
              'existing_budget_status':'budget_status','existing_distinct_receiving_accounts':'distinct_receiving_accounts',
              'existing_object_types':'internal_object_types','existing_denominator_change':'nonempty_denominator_change',
              'existing_role_transitions':'changed_role_transitions'}
    for reported,verified in mappings.items():
        same(b[reported],previous[verified],'all existing witness reporting fields')

fields=('population','anchor_nonempty','D0','missing_objects','missing_comparison_objects',
        'anchor_single_fraction','D0_over_2m','single_potentially_convertible_by_lattice',
        'safe_direct_objects','safe_direct_eligible_singletons_union',
        'safe_direct_distinct_singleton_conversion_capacity','guaranteed_single_by_lattice')
groups=[]
for model in 'RTP':
    b=[r for r in source_budgets if r['model']==model]
    expected={'sensitive_projects':len(b),'existing_certified_minima':sum(r['existing_budget_status']=='certified_global_minimum' for r in b),
              'pruned_certified_minima':sum(r['budget_status']=='certified_global_minimum' for r in b),
              'budgets_improved':sum(r['removed_by_pruning']>0 for r in b),
              'pruned_budget_range':[min(r['budget'] for r in b),max(r['budget'] for r in b)],'remaining_upper_bounds':[]}
    same(expected,summary['budget_summary'][model],'summary budget counts and range')
    structure={'tie_minimum_budget_witnesses':[r['index'] for r in b if r['attained_D']==0],
               'negative_minimum_budget_witnesses':[r['index'] for r in b if r['attained_D']<0],
               'all_single_to_multi_with_one_object_per_recipient':all(r['single_to_multi_accounts']==r['budget']==r['distinct_receiving_accounts']==r['changed_accounts'] for r in b),
               'all_query_denominators_unchanged':all(r['nonempty_denominator_change']==0 for r in b),
               'all_no_role_removal':all(r['roles_removed_instances']==0 for r in b),
               'assigned_source_types_total':dict(sum((Counter(r['internal_object_types']) for r in b),Counter())),
               'added_direct_roles_total':dict(sum((Counter(r['new_direct_role_types']) for r in b),Counter())),
               'budget_median':median(r['budget'] for r in b)}
    for label,denominator in [('budget_as_fraction_missing_min_median_max','missing_objects'),('changed_as_fraction_nonempty_min_median_max','anchor_nonempty_denominator')]:
        values=[r['budget']/r[denominator] for r in b]
        structure[label]=[min(values),median(values),max(values)]
    same(structure,reporting['witness_structure'][model],'all witness summary fields')
    for cat in ('robust_majority','robust_nonmajority','both_attained','unknown'):
        rows=[r for r in features if r['model']==model and r['original_status']==cat]
        gs={'model':model,'status':cat,'n':len(rows),'project_ids':[r['index'] for r in rows],
            'no_missing_projects':sum(r['missing_objects']==0 for r in rows),
            'missing_types_total':dict(sum((Counter(r['missing_types']) for r in rows),Counter()))}
        for field in fields:
            values=[r[field] for r in rows if r[field] is not None]
            gs[field]={'min':min(values),'median':median(values),'max':max(values),'sum':sum(values),'n_defined':len(values)} if values else None
        groups.append(gs)
        with_missing=[r for r in rows if r['missing_objects']>0]
        subgroup={'n':len(with_missing),'safe_capacity_covers_flip_lower_bound_ids':[r['index'] for r in with_missing if r['D0']>0 and 2*r['safe_direct_distinct_singleton_conversion_capacity']>=r['D0']]}
        for short,field in [('missing','missing_objects'),('D0','D0'),('population','population')]:
            values=[r[field] for r in with_missing]
            subgroup[short+'_min_median_max']=[min(values),median(values),max(values)] if values else []
        same(subgroup,reporting['missing_subgroups'][model][cat],'all missing subgroup report fields')
same(groups,read(SOURCE/'DESCRIPTIVE_GROUPS.json'),'all 12 descriptive groups')
changes=[]
for index in range(100):
    rows=[r for r in features if r['index']==index]
    if len({r['original_status'] for r in rows})>1:
        changes.append({'index':index,'repo':rows[0]['repo'],'models':{r['model']:{k:r[k] for k in ('original_status','D0','anchor_nonempty','population','safe_direct_distinct_singleton_conversion_capacity')} for r in rows}})
same(changes,reporting['cross_predicate_status_changes'],'exact cross-model changes')
merged={(r['index'],r['model']):r for r in read(SOURCE/'POST_ADDENDUM_SENSITIVE_BUDGETS.json')}
same(set(merged),{(r['index'],r['model']) for r in minimal+added},'39 merged budget identities')
for r in minimal+added:
    for k,v in r.items():
        if k not in ('old_status','new_status'):
            same(v,merged[r['index'],r['model']][k],'all merged budget statistics')
audit=read(SOURCE/'MECHANISM_AUDIT_ALL39.json')
same(audit['count'],39,'mechanism audit count')
same(audit['exceptions'],[],'mechanism audit exceptions')
same({(r['index'],r['model']) for r in audit['rows']},set(merged),'mechanism audit identities')
same(audit['all_checks_passed'],True,'mechanism audit pass')
for r in audit['rows']:
    same(r['exceptions'],[],'per-row audit exception')
    same(set(r['checks'].values()),{True},'per-row mechanism audit checks')
csv_rows={}
for stem in ('PROJECT_FEATURES','SENSITIVE_BUDGETS','POST_ADDENDUM_SENSITIVE_BUDGETS'):
    expected=read(SOURCE/(stem+'.json'))
    with (SOURCE/(stem+'.csv')).open(newline='') as stream:
        actual=list(csv.DictReader(stream))
    same(len(actual),len(expected),'CSV row count')
    for a,b in zip(actual,expected):
        for key,v in b.items():
            rendered=json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else '' if v is None else str(v)
            same(a[key],rendered,'CSV value '+stem+'/'+key)
    csv_rows[stem]=len(actual)
result={'status':'passed','all_descriptive_groups_verified':12,'all_reporting_summary_sections_verified':True,
        'all_base_budget_summary_fields_verified':True,'merged_minimum_budget_rows_verified':39,
        'mechanism_audit_rows_independently_supported':39,'CSV_rows_verified':csv_rows,
        'verifier_sha256':sha(Path(__file__))}
(HERE/'REPORTING_VERIFICATION.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result,indent=2,sort_keys=True))
