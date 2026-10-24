#!/usr/bin/env python3
"""Verify five new minimum-budget certificates and update the frozen 300-query census.
Numerical work is standard-library-only. No network or historical optimizer.
"""
from pathlib import Path
import argparse,collections,datetime,hashlib,json,sys
from injective_raw import Raw,f,maximum_matching
from object_evaluator import Graph
ROLES=('developer','reporter','merger','reviewer','commenter','cheerleader')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(profiles):
 s=sum(x.bit_count()==1 for x in profiles.values());m=sum(x.bit_count()>1 for x in profiles.values())
 return {'population':len(profiles),'single':s,'multi':m,'nonempty':s+m,'D':s-m}
def dump(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--package',type=Path,required=True);ap.add_argument('--legacy-run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();assert __debug__ and not a.out.exists();a.out.mkdir(parents=True)
 pins={Path(r['relative_path']).name:r for r in json.loads((a.package/'INPUT_GRAPHS.json').read_text())['graphs']};legacy=json.loads((a.legacy_run/'REPORT.json').read_text());assert legacy['status']=='passed' and legacy['reference_files_unchanged']
 old=json.loads((a.legacy_run/'fresh/prior_core/VERIFIED_MINIMUM_BUDGETS.json').read_text())+json.loads((a.legacy_run/'fresh/prior_core/VERIFIED_FOUR_PAIR_ADDITIONS.json').read_text());assert len(old)==39
 features=json.loads((a.legacy_run/'fresh/prior_core/VERIFIED_FEATURES.json').read_text());fm={(r['index'],r['model']):r for r in features};assert len(fm)==300
 # The old four additions are frozen separately; do not change their original status labels.
 state=json.loads((a.legacy_run/'fresh/prior_core/VERIFICATION_SUMMARY.json').read_text());summary=state['updated_partition_counts'];unknown=state['updated_unknown_ids'];assert unknown=={'R':[73],'T':[29,66,73],'P':[73]}
 rows=[];certs=[]
 for path in sorted((a.package/'reference/injective_completion').glob('*_complete.json')):
  c=json.loads(path.read_text());idx=int(c['graph'].split('__')[0]);model=c['model'];gp=a.package/'inputs/graphs'/c['graph'];pin=pins[gp.name];assert sha(gp)==pin['sha256']==c['graph_sha256'] and gp.stat().st_size==pin['bytes'];g=Raw(gp);second=Graph(gp);pop=g.population(model);anchor={o:-1 for o in g.missing};before=g.evaluate(model,anchor);assignment={int(o):u for o,u in c['assignments'].items()};after=g.evaluate(model,assignment);bs=stats(before);fs=stats(after)
  assert set(assignment)==set(g.missing) and all(u==-1 or u in pop for u in assignment.values())
  used=[(o,u) for o,u in assignment.items() if u!=-1];recipients={u for o,u in used};assert len(used)==len(recipients)
  # Exact full-role-set agreement against a separately implemented global object/edge evaluator.
  for aa,expected in [(anchor,before),(assignment,after)]:
   sets=second.eval(model,aa);assert set(sets)==set(expected)
   assert all(sum(1<<i for i,r in enumerate(ROLES) if r in sets[u])==expected[u] for u in expected)
  singleton_checks=[]
  for o,u in used:
   one=dict(anchor);one[o]=u;profiles=g.evaluate(model,one);sets=second.eval(model,one)
   assert all(sum(1<<i for i,r in enumerate(ROLES) if r in sets[v])==profiles[v] for v in profiles)
   assert profiles[u]==after[u] and all(profiles[v]==before[v] for v in pop if v!=u)
   assert f(before[u])-f(profiles[u])==2
   singleton_checks.append({'object':o,'recipient':u,'before_mask':before[u],'after_mask':after[u]})
  assert all(after[u]==before[u] for u in pop if u not in recipients)
  k=len(used);assert bs['D']>0 and k==(bs['D']+1)//2 and fs['D']==bs['D']-2*k<=0 and fs['nonempty']==bs['nonempty']
  # Rebuild an independent weight-two matching from raw singleton effects, then
  # truncate deterministically to the proven threshold and replay, not just copy certificates.
  edges={o:[u for u in pop if f(before[u])-f(g.actor(model,u,{o:u},[o]))==2] for o in g.missing};matching=maximum_matching(edges);assert len(matching)>=k
  generated=dict(anchor)
  for o,u in sorted(matching.items())[:k]:generated[o]=u
  gv=g.evaluate(model,generated);gs=stats(gv);assert gs['D']==bs['D']-2*k and gs['nonempty']==bs['nonempty']
  sv=second.eval(model,generated);assert all(sum(1<<i for i,r in enumerate(ROLES) if r in sv[u])==gv[u] for u in gv)
  generated_path=a.out/f'{idx:02d}_{model}_generated_minimum.json';dump(generated_path,{'graph':gp.name,'graph_sha256':sha(gp),'model':model,'assignments':{str(o):u for o,u in generated.items()},'anchor':bs,'attained':gs,'budget':k,'target':'D<=0, ties included'})
  assert idx in unknown[model];summary[model]['unknown']-=1;summary[model]['both_attained']+=1
  feature=fm[idx,model];assert bs['D']==feature['D0'];row={'index':idx,'model':model,'repo':feature['repo'],'D0':bs['D'],'budget':k,'attained_D':fs['D'],'missing_objects':len(g.missing),'anchor_nonempty_denominator':bs['nonempty'],'attained_nonempty_denominator':fs['nonempty'],'nonempty_denominator_change':0,'lower_bound_ceil_D0_over_2':k,'budget_status':'certified_global_minimum','certificate_kind':'injective_weight_two_matching'};rows.append(row)
  certs.append({'index':idx,'model':model,'input_certificate_sha256':sha(path),'graph_sha256':sha(gp),'complete_domain_checked':True,'all_account_role_sets_crosschecked':True,'singleton_role_set_checks':singleton_checks,'nonrecipients_unchanged':True,'anchor':bs,'attained':fs,'minimum_budget':k,'fresh_matching_size':len(matching),'generated_certificate_sha256':sha(generated_path)})
 assert len(rows)==5 and {m:summary[m] for m in 'RTP'}=={'R':{'robust_majority':70,'robust_nonmajority':16,'both_attained':14,'unknown':0},'T':{'robust_majority':70,'robust_nonmajority':15,'both_attained':15,'unknown':0},'P':{'robust_majority':70,'robust_nonmajority':15,'both_attained':15,'unknown':0}}
 for row in old:
  feature=fm[row['index'],row['model']];row['repo']=feature['repo'];row['missing_objects']=feature['missing_objects']
 allrows=old+rows;assert len(allrows)==44 and len({(r['index'],r['model']) for r in allrows})==44 and len({r['index'] for r in allrows})==15
 dump(a.out/'CURRENT_MINIMUM_BUDGETS_44.json',allrows);dump(a.out/'NEW_FIVE_CERTIFICATE_CHECKS.json',certs)
 # Publish all 300 updated classifications with original history retained explicitly.
 additions={(r['index'],r['model']) for r in json.loads((a.legacy_run/'fresh/prior_core/VERIFIED_FOUR_PAIR_ADDITIONS.json').read_text())};newpairs={(r['index'],r['model']) for r in rows};current=[]
 for r in features:
  key=r['index'],r['model'];status='both_attained' if key in additions|newpairs else r['original_status'];current.append({'index':r['index'],'model':r['model'],'repo':r['repo'],'original_status':r['original_status'],'current_status':status,'new_injective_certificate':key in newpairs})
 assert all(r['current_status']!='unknown' for r in current)
 for m in 'RTP':assert dict(collections.Counter(r['current_status'] for r in current if r['model']==m))=={k:v for k,v in summary[m].items() if v}
 dump(a.out/'CURRENT_MAJORITY_300.json',current)
 receipt={'status':'passed','observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'new_certificate_count':5,'current_minimum_rows':44,'distinct_projects':15,'current_partition_counts':summary,'all_300_majority_queries_classified':True,'historical_sharp_interval_projects':75,'historical_intervals_reoptimized':False,'scope':'Complete assignment replay and newly generated injective weight-two matching certificates, not a general mixed-completion optimizer. Sharpness refers only to minimum internal budget for D<=0. Prior interval routes and failed old constructions remain historical.','proof':'INJECTIVE_COMPLETION_PROOF.md','inputs':{'legacy_report_sha256':sha(a.legacy_run/'REPORT.json'),'graph_manifest_sha256':sha(a.package/'INPUT_GRAPHS.json')},'code':{n:sha(Path(__file__).parent/n) for n in ['replay_injective_current.py','injective_raw.py','object_evaluator.py']}}
 dump(a.out/'CURRENT_REPLAY_RECEIPT.json',receipt);print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
