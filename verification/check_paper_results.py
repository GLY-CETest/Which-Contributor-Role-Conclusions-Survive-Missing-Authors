#!/usr/bin/env python3
"""Check declared f738 manuscript numbers against an actual reproduction output.
This is a result-binding checker, not an independent graph evaluator or proof checker.
"""
from pathlib import Path
import argparse,json,hashlib,sys,os,csv
from collections import Counter

# Exact execution structure matters: accepting any 19 successful steps would
# also accept a truncated --figures run. The runner records its figure option
# in the first (bounds_and_majority) command, including in legacy receipts.
NUMERICAL_STAGES = (
 'bounds_and_majority', 'current_deterministic_808', 'canonical_pointwise_masks',
 'ranking_282', 'all_external_injective', 'cross_graph_identity',
 'population_census', 'three_factor_candidates', 'additional_validation',
 'exact_R_build', 'exact_R_verify', 'exact_TP_build', 'exact_TP_verify',
 'remaining_rank_build', 'remaining_rank_verify', 'current_rank_promotion',
 'tp_remaining_order_build', 'tp_remaining_order_verify',
 'tp_current_rank_promotion',
)
FIGURE_STAGE = 'current_rank_figure'

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,required=True);ap.add_argument('--out',type=Path);a=ap.parse_args()
 if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):ap.error('Assertions must be enabled')
 root=a.run.resolve();checks=[];sources={}
 def load(name):
  p=root/name;raw=p.read_bytes();sources[name]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
 def eq(label,actual,expected):
  if actual!=expected:raise ValueError(f'{label}: {actual!r} != {expected!r}')
  checks.append({'claim':label,'value':actual})
 report=load('REPORT.json')
 steps=report['steps']
 if not steps or not isinstance(steps[0].get('command'),list):
  raise ValueError('Missing first-stage command; cannot establish figures mode')
 figures_enabled='--figures' in steps[0]['command']
 expected_stages=NUMERICAL_STAGES+((FIGURE_STAGE,) if figures_enabled else ())
 eq(f'{len(expected_stages)}-stage completed replay',[(x['name'],x['exit_code']) for x in steps],[(name,0) for name in expected_stages])
 eq('pipeline status',report['status'],'passed')
 census=load('population.json');eq('counted population R/T/P',[census['R'],census['T_P']],[28368,28324])
 d=load('majority/historical/fresh/tables/missing_denominators.json');eq('Table 2 eligible/missing totals',[d['eligible_total'],d['missing_total'],d['graphs_with_missing']],[169806,3037,56])
 for typ,e,m in [('COMMIT',38502,2668),('COMMENT',89484,226),('ISSUE',13941,106),('PULL',12312,18),('REVIEW',15567,19)]:eq('Table 2 '+typ,[d['by_type'][typ]['eligible'],d['by_type'][typ]['missing']],[e,m])
 rows=load('majority/current/CURRENT_MAJORITY_300.json');eq('Table 4 all graph-model rows',len(rows),300)
 for model,nv,nn in [('R',14,16),('T',15,15),('P',15,15)]:eq('Table 4 majority partition '+model,dict(Counter(x['current_status'] for x in rows if x['model']==model)),{'robust_majority':70,'both_attained':nv,'robust_nonmajority':nn})
 mins=load('majority/current/CURRENT_MINIMUM_BUDGETS_44.json');eq('Table 7 all minimum rows',len(mins),44);eq('Table 7 distinct graphs',len({x['index'] for x in mins}),15)
 for x in mins:
  eq(f"Table 7 {x['model']}{x['index']} minimum",x['budget'],(x['D0']+1)//2)
  eq(f"Table 7 {x['model']}{x['index']} attained margin",x['attained_D'],x['D0']-2*x['budget'])
 gains=load('majority/historical/fresh/tables/gain_checks.json')
 eq('Table 3 R count-only/role majority',[gains['majority_R'][k] for k in ('simple_robust_majority','simple_robust_nonmajority','role_robust_majority','role_robust_nonmajority')],[69,13,70,16])
 eq('Table 3 noncoding coarse and exact ranges',[gains['noncoding_R'][k] for k in ('count_only_lower','count_only_upper','role_lower','role_upper')],[22535,25839,22838,24459])
 for mod,unc,env,typed,sep in [('R',7,89,-18,168),('T',8,-171,-286,138),('P',11,-179,-286,159)]:
  eq('Table 3 top3 '+mod,[gains['top3_membership'][mod][k] for k in ('outsider_pairs','count_only_uncertified','role_uncertified')],[180,unc,0])
  eq('Table 3 COM-REP bounds '+mod,[gains['COM_minus_REP_upper'][mod][k] for k in ('old_upper','typed_supply_upper')],[env,typed])
  eq('Table 5 weakest separation '+mod,gains['top3_membership'][mod]['weakest_role_separation'],sep)
 er=load('exact_R_check/independent_verification_summary.json');et=load('exact_TP_check/independent_verification_summary.json');eq('Exact COM-REP endpoints',[er['totals']['exact_upper_claim'],et['models']['T']['exact_endpoint_claim'],et['models']['P']['exact_endpoint_claim']],[-18,-326,-295])
 rr=load('remaining_rank/SUMMARY.json');eq('R last comparison nonsharp bracket',[rr['attained_F'],rr['full_domain_F_upper']],[-54,-45]);eq('R last comparison attained counts',[rr['attained_DEV_MER'],rr['attained_all6']],[301,247]);eq('R sharpness is not claimed',rr['sharpness_claimed'],False)
 tp=load('tp_remaining_order/SUMMARY.json');eq('T/P last comparison upper bounds',[tp['models'][m]['full_domain_F_upper'] for m in ('T','P')],[-93,10]);eq('T/P subset bounds',tp['subset_bound_count'],12600)
 fig=load('figures/output/FIGURE_DATA.json') if figures_enabled else None
 expected={'R':(4,5,0,0),'T':(4,3,1,1),'P':(3,2,2,2)}
 for m,ns in expected.items():
  rs=load('ranking/CURRENT_'+m+'_ADJACENT_NINE.json');co=Counter(r['current_status'] for r in rs);eq('Figure 2 adjacent classes '+m,[co[k] for k in ('strict_order_certified','reversal_attained','source_order_absent_at_alternative_anchor','unresolved')],list(ns))
  if figures_enabled:eq('Figure 2 fresh data '+m,fig['status_counts'][m],dict(co))
 if figures_enabled:
  eq('Figure 2 completion counts',fig['right_panel']['completion'],{'COM_CHE':1164,'REP_CHE':1165});eq('Figure 2 sufficient budget',fig['right_panel']['budget'],808)
 canonical=load('canonical/runtime/CANONICAL_QUOTA_CONSTRUCTION.json');eq('808 quota construction',[canonical['counts'][k] for k in ('base_role1','base_role4','base_role8','base_issue','extension_issue')],[632,90,14,18,54])
 # The Appendix B table is a fixed 16-member family, not a selected winner.
 cp='majority/historical/fresh/candidates/candidate_factor_matrix.csv';raw=(root/cp).read_bytes();sources[cp]=hashlib.sha256(raw).hexdigest()
 cr=list(csv.DictReader(raw.decode().splitlines()));actual={}
 for x in cr:
  bits=''.join(str(int(x[k]==v)) for k,v in [('account_domain','include_bot'),('commit_rule','exclusive_merged_commit'),('comment_parent_scope','other_all_parents'),('other_authorship_rule','absence_is_other')])
  actual[bits]=[int(x[k]) for k in ('quantity_matches','histogram_matches','histogram_l1')]
 expected_candidates={'1111':[1200,100,0],'1110':[1150,88,59],'1101':[1032,29,1009],'1100':[1016,29,1037],'1011':[1099,97,6],'1010':[1049,86,65],'1001':[931,29,1015],'1000':[915,29,1043],'0111':[1104,69,44],'0110':[1053,63,105],'0101':[950,25,1028],'0100':[932,25,1057],'0011':[1039,68,48],'0010':[988,62,109],'0001':[885,25,1034],'0000':[867,25,1063]}
 eq('Table 9 complete candidate family',actual,expected_candidates)
 weak=load('majority/historical/fresh/baseline_TP/WEAKEST_DECOMPOSITION_VERIFICATION.json')
 for m,vals in [('R',[1665,1497,168]),('T',[1593,1455,138]),('P',[1608,1449,159])]:eq('Table 5 margin/loss/gap '+m,[weak[m][k] for k in ('initial_COM_minus_COM_CHE_margin','certified_margin_loss_upper_bound','certified_margin_lower_bound')],vals)
 result={'status':'passed','paper_sha256':hashlib.sha256((Path(__file__).resolve().parents[1]/'paper.pdf').read_bytes()).hexdigest(),'numeric_targets_source_paper_sha256':'f73803c9fd7608ef0eafd6e109466f2eb0ecc257eda68b39224a4517b5587703','figures_enabled':figures_enabled,'completed_stages':len(expected_stages),'checks':checks,'source_sha256':sources,'scope':'Checks explicit manuscript numeric targets against supplied reports; does not establish a fresh graph replay, historical graph completeness, original extraction, proof validity or public access.'}
 if a.out:a.out.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'status':'passed','figures_enabled':figures_enabled,'completed_stages':len(expected_stages),'checks':len(checks),'source_files':len(sources)},indent=2))
if __name__=='__main__':main()
