#!/usr/bin/env python3
"""Numeric/classification comparison only. Never runs or modifies scientific methods."""
import argparse,collections,csv,json,pathlib
a=argparse.ArgumentParser(description=__doc__);a.add_argument('--package',type=pathlib.Path,required=True);a.add_argument('--out',type=pathlib.Path,required=True);args=a.parse_args()
B=args.out.resolve(strict=True);P=args.package.resolve(strict=True)
Q=('strict_single_role_majority','CHE_only_gt_REP_only','REP_only_gt_COM_only')
def main():
 oldN={r['case_id']:r for r in json.loads((P/'results/N_records.json').read_text())['rows']}
 oldC={(int(r['queue_index']),r['query']):r for r in csv.DictReader((P/'results/C_query_evidence_rows.csv').open())}
 registry={r['case_id']:r for r in json.loads((P/'protocol/cases.json').read_text())['cases']}
 mismatches=[];rows=[];failed=[];stage=collections.Counter();counts={s:collections.Counter() for s in ('N','C')};checked=0
 def eq(cid,path,a,b):
  nonlocal checked
  checked+=1
  if a!=b:mismatches.append({'case_id':cid,'field':path,'new':a,'recorded':b})
 for path in sorted((B/'cases').glob('*/result.json')):
  r=json.loads(path.read_text());cid=r['case_id'];case=registry[cid];scenario=case['scenario']
  if r.get('status')!='reference_case_finished':failed.append({'case_id':cid,'status':r.get('status')});continue
  s=r['simple'];o=r['oracle'];b=r['bundle'];a=s['audit'];t=s['typed']
  stage[(scenario,'all_complete',r['all_applicable_stages_complete'])]+=1
  for q in Q:
   v=a['queries'][q];l0=v['L0']['classification'];l1=v['L1']['classification'];label=l1;oe=o.get('query_evidence',{}).get(q,{}).get('classification','unresolved')
   if label=='unresolved':label=oe
   if q==Q[2] and b['status']=='verified_bundle_result':
    if b['classification']!='unresolved':label=b['classification']
    elif b.get('both_truth_values_all_saved_witnesses',b.get('both_truth_values_have_witnesses',False)):label='variable'
   counts[scenario][label]+=1;rows.append({'case_id':cid,'query':q,'L0':l0,'L1':l1,'oracle_status':o['status'],'oracle_evidence':oe,'final':label,'bundle_status':b['status'] if q==Q[2] else 'not_applicable_other_query','bundle_upper_endpoint_exact':q==Q[2] and b.get('upper_endpoint_exact',False)})
   if scenario=='N':
    old=oldN[cid];ov=old['queries'][q]
    for layer in ('L0','L1'):
     for key in ('lower','upper','classification'):eq(cid,f'{q}.{layer}.{key}',v[layer][key],ov[layer][key])
    eq(cid,f'{q}.anchor',v['anchor'],ov['anchor'])
    expected=ov['L1']['classification']
    if expected=='unresolved':expected=old['oracle'].get('query_evidence',{}).get(q,{}).get('classification','unresolved')
    if q==Q[2]:expected=old['bundle_combined_classification']
    eq(cid,q+'.final',label,expected)
    for side in ('min','max'):
     if q in old.get('oracle_extrema',{}) and q in o.get('extrema',{}):eq(cid,f'{q}.oracle.{side}',o['extrema'][q][side],old['oracle_extrema'][q][side])
   else:
    old=oldC[(case['queue_index'],q)]
    for key,value in [('L0',l0),('L1',l1),('final',label),('oracle_status',o['status']),('oracle_evidence',oe),('bundle_status',rows[-1]['bundle_status'])]:eq(cid,q+'.'+key,value,old[key])
    eq(cid,q+'.bundle_upper_endpoint_exact',rows[-1]['bundle_upper_endpoint_exact'],old['bundle_upper_endpoint_exact']=='True')
    applicable=q==Q[2] and b['status']=='verified_bundle_result'
    typed_ok=q==Q[2] and t['status']=='verified_typed_bound'
    universal=lambda x:x in ('universal_true','universal_false')
    post_structure=t['classification'] if typed_ok and universal(t['classification']) else l1
    post_oracle=post_structure if universal(post_structure) else oe
    newL1=l0=='unresolved' and universal(l1)
    tightL1=v['L1']['lower']>v['L0']['lower'] or v['L1']['upper']<v['L0']['upper']
    typed_new=typed_ok and l1=='unresolved' and universal(t['classification'])
    bundle_new=applicable and post_oracle=='unresolved' and universal(label)
    bundle_var=applicable and post_oracle=='unresolved' and label=='variable'
    endpoint=applicable and b.get('C_new_upper_attainment_evidence',False)
    btight=applicable and b.get('upper_tightened',False)
    flags={'L1_new_universal':newL1,'typed_new_universal':typed_new,'oracle_new_universal':post_structure=='unresolved' and universal(oe),'bundle_new_universal_over_all_prior':bundle_new,'oracle_first_variable':post_structure=='unresolved' and oe=='variable','bundle_first_variable_over_saved_oracle':bundle_var,'L1_interval_tightened':tightL1,'L1_only_interval_tightening':tightL1 and not newL1,'typed_upper_tightened':typed_ok and t.get('upper_tightened',False),'typed_only_interval_tightening':typed_ok and t.get('upper_tightened',False) and not typed_new,'bundle_upper_tightened':btight,'bundle_algorithmic_interval_tightening_without_new_classification':btight and not bundle_new and not bundle_var,'oracle_complete_interval_exact':o.get('exact',False),'bundle_new_upper_endpoint_evidence_over_all_prior':endpoint,'bundle_only_endpoint_addition':endpoint and not bundle_var and not bundle_new}
    rows[-1].update(flags)
    for key,value in flags.items():eq(cid,q+'.'+key,value,old[key]=='True')

  if scenario=='N':
   old=oldN[cid]
   for name,new in [('typed',t),('bundle',b)]:
    prior=old[name];eq(cid,name+'.status',new['status'],prior['status'])
    for key in ('lower','upper','upper_endpoint_lower','upper_endpoint_upper','upper_endpoint_exact','classification'):
     if key in prior:eq(cid,name+'.'+key,new.get(key),prior[key])
 result={'scope':'new same-input reference replay versus historical numeric projection; different witnesses allowed; C historical numeric endpoint values not in source CSV','replayed_cases':len({r['case_id'] for r in rows}),'planned_cases':1281,'query_rows':len(rows),'field_comparisons':checked,'mismatch_count':len(mismatches),'mismatches':mismatches,'failed_cases':failed,'new_final_counts':{k:dict(v) for k,v in counts.items()},'completion_states':[{'scenario':k[0],'all_complete':k[2],'count':v} for k,v in stage.items()]}
 for name,data in [('comparison.json',result),('new_query_rows.json',rows)]:
  temp=B/(name+'.tmp');temp.write_text(json.dumps(data,indent=2)+'\n');temp.replace(B/name)
 print(json.dumps({k:v for k,v in result.items() if k not in ('mismatches',)},indent=2))
if __name__=='__main__':main()
