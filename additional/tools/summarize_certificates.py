#!/usr/bin/env python3
import argparse,collections,json,pathlib
a=argparse.ArgumentParser();a.add_argument('--out',type=pathlib.Path,required=True);args=a.parse_args();B=args.out.resolve(strict=True)

def main():
 totals={s:collections.Counter() for s in ('N','C')}
 for p in (B/'cases').glob('*/result.json'):
  r=json.loads(p.read_text());s=r.get('scenario')
  if s not in totals or r.get('status')!='reference_case_finished':continue
  t=totals[s];t['cases']+=1;o=r['oracle'];b=r['bundle'];q='REP_only_gt_COM_only'
  t['oracle_complete']+=o['status']=='complete';t['oracle_assignments_checked']+=o.get('assignments_checked',0)
  t['oracle_endpoint_assignment_count']+=sum(k in e for e in o.get('extrema',o.get('observed_extrema',{})).values() for k in ('min_assignment','max_assignment'))
  if b['status']=='pending_review':t['original_gate_pending']+=1
  if b['status']=='verified_bundle_result':
   t['complete_bundle_assignments']+=r['certificate'] is not None;t['exact_maxF']+=b['upper_endpoint_exact']
   prior=r['simple']['audit']['queries'][q]['L1']['classification']
   if prior=='unresolved':prior=o.get('query_evidence',{}).get(q,{}).get('classification','unresolved')
   var=prior=='unresolved' and b.get('both_truth_values_all_saved_witnesses',b['both_truth_values_have_witnesses'])
   endpoint=b['upper_endpoint_exact'] and not b.get('C_prior_upper_already_attained_all_saved',b['prior_upper_already_attained'])
   newu=prior=='unresolved' and b['classification'] in ('universal_true','universal_false')
   t['bundle_first_variable']+=var;t['bundle_new_upper_endpoint']+=endpoint;t['bundle_endpoint_only']+=endpoint and not var and not newu and (s=='C' or not b['upper_tightened']);t['bundle_upper_tightened']+=b['upper_tightened'];t['bundle_new_universal']+=newu
   for query,v in r['simple']['audit']['queries'].items():
    t['L1_new_universal']+=v['L0']['classification']=='unresolved' and v['L1']['classification']!='unresolved'
  else:
   for query,v in r['simple']['audit']['queries'].items():t['L1_new_universal']+=v['L0']['classification']=='unresolved' and v['L1']['classification']!='unresolved'
 data={'scope':'new frozen-input reference replay; no historical assignment identity claim','totals':{s:dict(t) for s,t in totals.items()}}
 (B/'certificate_summary.json').write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data,indent=2))
if __name__=='__main__':main()
