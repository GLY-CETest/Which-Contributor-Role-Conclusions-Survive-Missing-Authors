#!/usr/bin/env python3
"""282-object fixed-witness extension with two raw evaluators.
The current 808-object witness is constructed separately by canonical/run.py.
Not a general weighted optimizer or a minimum ranking-budget claim.
"""
from pathlib import Path
import argparse,collections,hashlib,json,datetime,sys
sys.dont_write_bytecode=True
from injective_raw import Raw,maximum_matching
from object_evaluator import Graph
from ranking_summary import build_current_summary
ROLES=('developer','reporter','merger','reviewer','commenter','cheerleader')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def sign(x,A,B):return int(x==B)-int(x==A)
def rank(h):return [k for k,v in sorted(h.items(),key=lambda kv:(-kv[1],kv[0])) if k]
def dualcover(adj,matching):
 reverse={u:o for o,u in matching.items()};left=set(adj)-set(matching);right=set();stack=list(left)
 while stack:
  o=stack.pop()
  for u in adj[o]:
   if matching.get(o)==u or u in right:continue
   right.add(u)
   if u in reverse and reverse[u] not in left:left.add(reverse[u]);stack.append(reverse[u])
 coverleft=set(adj)-left
 assert all(o in coverleft or u in right for o,vs in adj.items() for u in vs)
 assert len(coverleft)+len(right)==len(matching)
 return sorted(coverleft),sorted(right)
def check_profiles(g,second,a):
 v=g.evaluate('R',a);sv=second.eval('R',a);assert set(v)==set(sv)
 assert all(v[u]==sum(1<<i for i,r in enumerate(ROLES) if r in sv[u]) for u in v)
 return v

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--package',type=Path,required=True);ap.add_argument('--prior-run',type=Path,required=True);ap.add_argument('--canonical-run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 # Stable root-relative provenance requires the three outputs under one run root.
 # Reject unsupported standalone layouts before creating outputs or evaluating graphs.
 run_root=a.out.resolve().parent;package_root=a.package.resolve().parent
 if not all(p.resolve().is_relative_to(run_root) for p in (a.prior_run,a.canonical_run)):
  ap.error('--prior-run and --canonical-run must be within the parent of --out (the run root)')
 assert __debug__ and not a.out.exists();a.out.mkdir(parents=True)
 canonical=json.loads((a.canonical_run/'REPORT.json').read_text());assert canonical['status']=='passed' and canonical['errors']==0 and canonical['counts']=={'base_role1':632,'base_role4':90,'base_role8':14,'base_issue':18,'extension_issue':54};verified=json.loads((a.canonical_run/'runtime/RESULT.json').read_text());assert verified['stage_totals']['final']['histogram']['48']==1164 and verified['stage_totals']['final']['histogram']['34']==1165;prior=json.loads((a.prior_run/'REPORT.json').read_text());assert prior['status']=='passed';pins={Path(x['relative_path']).name:x for x in json.loads((a.package/'INPUT_GRAPHS.json').read_text())['graphs']};source=a.package/'reference/baseline/ebce_next_20261010/analysis/top10_order_witnesses.json';oldcases=json.loads(source.read_text());graphs=[];native=set()
 for name,pin in sorted(pins.items()):
  p=a.package/'inputs/graphs'/name;assert sha(p)==pin['sha256'] and p.stat().st_size==pin['bytes'];g=Raw(p);second=Graph(p);graphs.append((name,g,second))
  for o in g.missing:
   key=json.dumps(g.addr[o]);assert key not in native;native.add(key)
 assert len(graphs)==100 and len(native)==3037
 results=[]
 for A,B,target in [(1,50,132)]:
  old=next(x for x in oldcases if x['A']==A and x['B']==B);ow={x['index']:x for x in old['witnesses']};oldhist=collections.Counter();newhist=collections.Counter();anchorhist=collections.Counter();records=[];added=0;nb=ob=matching_total=cover_total=0;types=collections.Counter();changes=collections.Counter();excluded=0
  stored=None
  if target:stored={r['graph']:r for r in json.loads((a.package/f'reference/ranking_extension/{A}_{B}_complete.json').read_text())['graphs']};assert len(stored)==100
  for name,g,second in graphs:
   idx=int(name.split('__')[0]);w=ow[idx];orig={int(o):u for o,u in w['assignments'].items()};before=check_profiles(g,second,orig);h=collections.Counter(before.values());assert h[A]==w['A'] and h[B]==w['B'];oldhist.update(h);anchor=g.evaluate('R',{o:-1 for o in g.missing});anchorhist.update(anchor.values());used={u for u in orig.values() if u!=-1};assert len(used)==sum(u!=-1 for u in orig.values());ob+=len(used);new=dict(orig);newpairs=[];restricted=None
   if (A,B)==(48,34):
    for o in g.missing:
     if added>=target:break
     if g.kind[o]!='ISSUE' or orig[o]!=-1:continue
     for u in g.population('R'):
      if added>=target:break
      if u in used or new[o]!=-1 or anchor[u]!=32:continue
      z=g.actor('R',u,{o:u},[o])
      if z!=34:continue
      new[o]=u;used.add(u);newpairs.append((o,u));added+=1
      # The old safe-direct filter excluded every new Issue because it is a
      # target of an existing reaction or a parent of a known-authored Comment.
      comparison=any((k=='REACTS' and obj==o) or (k=='AUTHORS' and g.kind[obj]=='COMMENT' and o in g.parents[obj]) for actor in g.population('R') for obj,k in g.actions[actor])
      assert comparison;excluded+=1
   else:
    adj={};weights={};free=[u for u in g.population('R') if u not in used]
    for o in g.missing:
     if orig[o]!=-1:continue
     es=[]
     for u in free:
      z=g.actor('R',u,orig|{o:u},[o]);gain=sign(z,A,B)-sign(before[u],A,B)
      if gain>0:es.append(u);weights[o,u]=(gain,before[u],z)
     if es:adj[o]=es
    matching=maximum_matching(adj);lc,rc=dualcover(adj,matching);matching_total+=len(matching);cover_total+=len(lc)+len(rc)
    if (A,B)==(5,63):assert all(v[0]==1 for v in weights.values());restricted={'matching':matching,'vertex_cover_objects':lc,'vertex_cover_accounts':rc,'positive_edges':len(weights)}
    for o,u in matching.items():
     if target is not None and added>=target:break
     assert weights[o,u][0]==1 and new[o]==-1 and u not in used
     new[o]=u;used.add(u);newpairs.append((o,u));added+=1
   assert set(new)==set(g.missing) and all(u==-1 or u in g.population('R') for u in new.values());assert len(used)==sum(u!=-1 for u in new.values())
   assert all(new[o]==u for o,u in orig.items() if u!=-1)
   after=check_profiles(g,second,new);nh=collections.Counter(after.values());newhist.update(nh);nb+=len(used)
   delta={u:(before[u],after[u]) for u in before if before[u]!=after[u]};assert set(delta)=={u for o,u in newpairs};changes.update(delta.values());types.update(g.kind[o] for o,u in newpairs)
   for o,u in newpairs:
    singleton=dict(orig);singleton[o]=u;v=check_profiles(g,second,singleton);assert v[u]==after[u] and all(v[z]==before[z] for z in v if z!=u)
   if stored:
    sr=stored[name];assert sr['sha256']==sha(g.path);sa={int(o):u for o,u in sr['assignments'].items()};sv=check_profiles(g,second,sa);assert sv==after and sa==new
   records.append({'graph':name,'sha256':sha(g.path),'complete_assignment':new,'added':[{'object':o,'recipient':u,'type':g.kind[o]} for o,u in newpairs],'new_histogram':dict(nh),'full_role_changes':{str(u):list(v) for u,v in delta.items()},'restricted_dual':restricted})
  result={'A':A,'B':B,'model':'R','old_budget':ob,'new_budget':nb,'added_objects':added,'old_difference':oldhist[B]-oldhist[A],'new_difference':newhist[B]-newhist[A],'attained_A':newhist[A],'attained_B':newhist[B],'old_pooled_histogram':dict(oldhist),'new_pooled_histogram':dict(newhist),'anchor_pooled_histogram':dict(anchorhist),'new_types':dict(types),'new_role_changes':{f'{x}->{y}':v for (x,y),v in changes.items()},'matching_size':matching_total,'vertex_cover_size':cover_total,'old_comparison_excluded_new_Issues':excluded,'graphs':records}
  if (A,B)==(48,34):assert (ob,nb,added,newhist[A],newhist[B],excluded)==(754,808,54,1164,1165,54);assert rank(anchorhist)[:5]==[32,2,16,48,34] and rank(newhist)[:5]==[32,2,16,34,48]
  elif (A,B)==(1,50):assert (ob,nb,added,newhist[A],newhist[B])==(150,282,132,622,623);assert types=={'COMMENT':90,'ISSUE':42}
  else:assert matching_total==cover_total==174 and result['old_difference']==-228 and result['new_difference']==-54;result['scope']='Only fixed prior witness, originally external objects, previously unused recipients, one object per recipient; maximum-cardinality positive-edge matching with matching-cover certificate. All positive gains1 here. This is not full-domain nonreversal evidence.'
  dump(a.out/f'FRESH_{A}_{B}_COMPLETE.json',result);results.append({k:v for k,v in result.items() if k not in ['graphs','old_pooled_histogram','new_pooled_histogram','anchor_pooled_histogram']});print(A,B,nb,result['new_difference'],flush=True)
 # Existing lower guarantee is established by the just-completed prior pipeline.
 typed=json.loads((a.prior_run/'historical/fresh/tables/gain_checks.json').read_text());assert all(typed['top3_membership'][m]['role_uncertified']==0 and typed['COM_minus_REP_upper'][m]['typed_supply_upper']<0 for m in 'RTP')
 # The pure builder binds every current classification to its selected evidence.
 # Package/run roots stay stable when reproduce.py copies this list into figures/.
 evidence_paths={
  'legacy_rows':a.package/'reference/baseline/ebce_next_20261010/analysis/top10_order_results.json',
  'legacy_witnesses':source,
  'typed':a.prior_run/'historical/fresh/tables/gain_checks.json',
  'canonical_result':a.canonical_run/'runtime/RESULT.json',
  'canonical_assignment':a.canonical_run/'runtime/CANONICAL_QUOTA_CONSTRUCTION.json',
  'extension':a.out/'FRESH_1_50_COMPLETE.json'}
 locations={k:('package',p.resolve().relative_to(package_root).as_posix()) if k.startswith('legacy_') else ('run',p.resolve().relative_to(run_root).as_posix()) for k,p in evidence_paths.items()}
 current=build_current_summary({k:p.read_bytes() for k,p in evidence_paths.items()},evidence_origin='current_pipeline_evidence',source_locations=locations)
 counts=dict(collections.Counter(r['current_status'] for r in current));assert counts=={'strict_order_certified':3,'reversal_attained':5,'unresolved':1}
 dump(a.out/'CURRENT_R_ADJACENT_NINE.json',current)
 receipt={'status':'passed','observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'graphs':100,'missing_native_objects':3037,'results':results,'R_current_adjacent_counts':counts,'T_P_statuses_unchanged':True,'longest_universally_guaranteed_strict_identity_prefix_R':3,'longest_uniform_prefix_RTP':3,'prefix_evidence':'Universal top-three evidence from prior run and separately verified deterministic808 canonical run. This script constructs282 only. Does not claim independently longest T/P prefix.','canonical_receipt_sha256':sha(a.canonical_run/'REPORT.json'),'canonical_result_sha256':sha(a.canonical_run/'runtime/RESULT.json'),'historical_MILP_rerun':False,'minimum_ranking_budget_claimed':False,'general_weighted_optimizer_claimed':False,'source_sha256':sha(Path(__file__)),'summary_builder_sha256':sha(Path(__file__).with_name('ranking_summary.py')),'current_summary_schema_version':2,'prior_receipt_sha256':sha(a.prior_run/'REPORT.json')};dump(a.out/'RANKING_EXTENSION_RECEIPT.json',receipt)
if __name__=='__main__':main()
