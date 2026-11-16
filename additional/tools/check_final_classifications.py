#!/usr/bin/env python3
"""Derive/check merged final classifications from unchanged per-case evidence."""
import argparse,collections,csv,json,pathlib
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=pathlib.Path,required=True);parser.add_argument('--write-index',action='store_true');args=parser.parse_args();root=args.root
load=lambda p:json.loads(p.read_text())
registry=load(root/'reference/protocol/cases.json')['cases'];oldN={r['case_id']:r for r in load(root/'reference/results/N_records.json')['rows']};oldC={(int(r['queue_index']),r['query']):r for r in csv.DictReader((root/'reference/results/C_query_evidence_rows.csv').open())}
fields=['case_id','scenario','model','query','L1_bound_classification','oracle_evidence_classification','bundle_bound_classification','both_answers_witnessed','merged_final_classification','evidence_file'];rows=[];counts=collections.defaultdict(collections.Counter)
for c in registry:
 cid=c['case_id'];rel=f'replay/cases/{cid}/result.json';r=load(root/rel);assert r['case_id']==cid and r['all_applicable_stages_complete'] is True
 for q in c['queries']:
  l1=r['simple']['audit']['queries'][q]['L1']['classification'];oracle=r['oracle'].get('query_evidence',{}).get(q,{}).get('classification','unresolved');final=l1 if l1!='unresolved' else oracle
  b=r['bundle'];bclass='not_applicable';dual=False
  if q=='REP_only_gt_COM_only' and b['status']=='verified_bundle_result':
   bclass=b['classification'];dual=b.get('both_truth_values_all_saved_witnesses',b.get('both_truth_values_have_witnesses',False))
   if bclass!='unresolved':final=bclass
   elif dual:final='variable'
  if c['scenario']=='C':expected=oldC[(c['queue_index'],q)]['final']
  else:
   old=oldN[cid];expected=old['queries'][q]['L1']['classification']
   if expected=='unresolved':expected=old['oracle'].get('query_evidence',{}).get(q,{}).get('classification','unresolved')
   if q=='REP_only_gt_COM_only':expected=old['bundle_combined_classification']
  assert final==expected,(cid,q,final,expected)
  row=dict(zip(fields,[cid,c['scenario'],c['model'],q,l1,oracle,bclass,str(dual).lower(),final,rel]));rows.append(row);counts[c['scenario']][final]+=1
assert len(rows)==3843 and len({(x['case_id'],x['query']) for x in rows})==3843
assert dict(counts['N'])=={'universal_false':354,'universal_true':123,'variable':30,'unresolved':42}
assert dict(counts['C'])=={'universal_false':1964,'universal_true':392,'variable':239,'unresolved':699}
example=next(x for x in rows if x['case_id']=='N-0031' and x['query']=='REP_only_gt_COM_only');assert example['bundle_bound_classification']=='unresolved' and example['merged_final_classification']=='variable'
path=root/'results/final_classifications.csv'
if args.write_index:
 with path.open('w',newline='') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
else:
 with path.open(newline='') as f:stored=list(csv.DictReader(f))
 assert stored==rows,'final classification index differs from merged fixed evidence'
print(json.dumps({'status':'pass','case_count':1281,'query_count':len(rows),'final_counts':{k:dict(v) for k,v in counts.items()},'N_0031_REP_COM':example,'scope':'classification combination and stored-record comparison; not a fresh raw-input proof'},indent=2))
