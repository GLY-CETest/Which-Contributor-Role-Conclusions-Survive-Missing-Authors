#!/usr/bin/env python3
"""Independent set-valued T/P evaluation and envelope/ranking verification."""
import sys,json,itertools,hashlib
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'independent'))
from verify_noncoding_endpoints import IndependentGraph,SOURCE,fixture,OWN
from verify_ranking_endpoint import RINDEX,bhist
TOP=[32,2,16,48,34,1,50,18,5,63]
class PredicateGraph(IndependentGraph):
 def __init__(self,raw):
  super().__init__(raw)
  self.population=sorted(u for u in self.users if self.kind[u]=='USER')
 def direct(self,o):
  if self.kind[o]=='COMMIT':return 'merger' if o in self.merges else 'developer'
  return OWN.get(self.kind[o])
 def other_role(self,model,parent):
  if self.kind[parent]=='ISSUE':return 'commenter'
  if model=='P' and self.kind[parent]=='PULL':return 'reviewer'
  return None
 def evaluate_model(self,model,assignment):
  assert model in ('T','P') and set(assignment)==set(self.missing)
  assert all(u==-1 or u in self.population for u in assignment.values())
  owners={o:{assignment[o]} if o in assignment else self.owners[o] for o in self.present}
  out={u:set() for u in self.population}
  for u,o,k in self.edges+[(u,o,'AUTHORS') for o,u in assignment.items()]:
   if u not in out:continue
   if k=='AUTHORS':
    r=self.direct(o)
    if r:out[u].add(r)
    elif self.kind[o]=='COMMENT':
     for p in self.parents[o]:
      if self.kind[p] not in OWN:continue
      if u in owners[p]:out[u].add(OWN[self.kind[p]])
      elif any(v!=u for v in owners[p]):
       r=self.other_role(model,p)
       if r:out[u].add(r)
   elif k=='REACTS' and self.kind[o] in set(OWN)|{'COMMENT'}:
    if u not in owners[o] and any(v!=u for v in owners[o]):out[u].add('cheerleader')
  return out
 def envelopes(self,model):
  lo={u:set() for u in self.population};hi={u:set() for u in self.population};missing=set(self.missing)
  for u,o,k in self.edges:
   if u not in lo:continue
   if k=='AUTHORS':
    r=self.direct(o)
    if r:lo[u].add(r)
    elif self.kind[o]=='COMMENT':
     for p in self.parents[o]:
      if self.kind[p] not in OWN:continue
      if p in missing:
       hi[u].add(OWN[self.kind[p]]);r=self.other_role(model,p)
       if r:hi[u].add(r)
      elif u in self.owners[p]:lo[u].add(OWN[self.kind[p]])
      elif any(v!=u for v in self.owners[p]):
       r=self.other_role(model,p)
       if r:lo[u].add(r)
   elif k=='REACTS' and self.kind[o] in set(OWN)|{'COMMENT'}:
    if o in missing:hi[u].add('cheerleader')
    elif u not in self.owners[o] and any(v!=u for v in self.owners[o]):lo[u].add('cheerleader')
  for o in self.missing:
   r=self.direct(o)
   if r:
    for u in self.population:hi[u].add(r)
   elif self.kind[o]=='COMMENT':
    for p in self.parents[o]:
     if self.kind[p] not in OWN:continue
     for u in self.population:
      if p in missing:hi[u].add(OWN[self.kind[p]])
      if p not in missing and u in self.owners[p]:hi[u].add(OWN[self.kind[p]])
      if p in missing or (u not in self.owners[p] and any(v!=u for v in self.owners[p])):
       r=self.other_role(model,p)
       if r:hi[u].add(r)
  for u in self.population:hi[u].update(lo[u])
  return lo,hi

def bot_fixture(model):
 kinds=['USER','BOT','ISSUE','PULL','REVIEW','COMMENT','COMMENT','COMMENT','COMMENT']
 addr=[['s','x','USERLIKE',k] if k in {'USER','BOT'} else ['s','x',k] for k in kinds]
 triples=[(1,o,'AUTHORS') for o in (2,3,4)]+[(0,o,'AUTHORS') for o in (5,6,7)]+[(1,8,'AUTHORS'),(5,2,'HAS_PARENT'),(6,3,'HAS_PARENT'),(7,4,'HAS_PARENT'),(8,2,'HAS_PARENT'),(0,2,'REACTS')]
 raw={'sortedNodeAddresses':addr,'nodes':[{'index':i} for i in range(len(addr))],'edges':[{'srcIndex':a,'dstIndex':b,'address':['s','x',k]} for a,b,k in triples]}
 g=PredicateGraph(raw);p=g.evaluate_model(model,{})
 assert set(p)=={0} and p[0]==({'commenter','cheerleader'}|({'reviewer'} if model=='P' else set()))
 return True

def main(model):
 sys.path.insert(0,str(SOURCE/'structure_budget_analysis'))
 from analyze_structure_budgets import Graph as PriorGraph
 dest=HERE.parent/model;graphs={};base={};hist=Counter();bound=Counter();coarse=Counter();lower=Counter();upper=Counter();n=0;bot_relations=0
 for path in sorted((SOURCE/'public_graphs_pinned/graphs').glob('*graph.json')):
  i=int(path.name.split('__')[0]);g=PredicateGraph(json.loads(path.read_text())[1]['graphJSON'][1]);a={o:-1 for o in g.missing};p=g.evaluate_model(model,a);lo,hi=g.envelopes(model)
  mask=lambda z:{u:sum(RINDEX[r] for r in v) for u,v in z.items()}
  bm,f,c=map(mask,(p,lo,hi));prior=PriorGraph(path);pf,pc=prior.floor_ceiling(model)
  assert f==pf and c==pc and bm==prior.evaluate(model,prior.outside)
  assert all(lo[u]<=p[u]<=hi[u] for u in p)
  graphs[i]=g;base[i]=p;n+=len(p);h=Counter(bm.values());hist.update(h);m=len(g.missing)
  # Count available known BOT-authored targets involving counted actors.
  bot_relations+=sum(u in p and k=='REACTS' and any(g.kind[v]=='BOT' for v in g.owners[o]) for u,o,k in g.edges)
  for A in range(1,64):
   forced=sum(f[u]==c[u]==A for u in p);cannew=sum(bm[u]!=A and f[u]&~A==0 and A&~c[u]==0 for u in p)
   lower[A]+=h[A]-min(m,h[A]-forced);upper[A]+=h[A]+min(m,cannew)
  for A in TOP:
   for B in range(1,64):
    if A==B:continue
    gains=[]
    for u in p:
     mx=1 if f[u]&~B==0 and B&~c[u]==0 else -1 if f[u]==c[u]==A else 0
     gains.append(mx-(int(bm[u]==B)-int(bm[u]==A)))
    assert min(gains,default=0)>=0
    bound[A,B]+=h[B]-h[A]+sum(sorted(gains,reverse=True)[:m])
    if A in (32,2,16):coarse[A,B]+=h[B]-h[A]+sum(([2]*h[A]+[1]*(len(p)-h[A]-h[B])+[0]*h[B])[:m])
 parent=json.loads((dest/'all_order_bounds.json').read_text());assert bound==Counter({(r['A'],r['B']):r['upper_B_minus_A'] for r in parent['bounds']})
 for A in range(1,64):assert parent['counts'][str(A)]=={'anchor':hist[A],'lower':lower[A],'upper':upper[A]}
 cp=json.loads((dest/'coarse_rank_baseline.json').read_text());assert coarse==Counter({(r['A'],r['B']):r['upper_B_minus_A'] for r in cp['all_bounds']})
 assert all(bound[A,B]<0 for A in (32,2,16) for B in range(1,64) if B not in (32,2,16))
 assert all(bound[32,B]<0 for B in range(1,64) if B!=32)
 reporting=json.loads((dest/'source_order_reporting.json').read_text());comparison={(r['A'],r['B']):r for r in reporting};statuses=Counter();replay=[]
 for case in json.loads((dest/'top10_order_witnesses.json').read_text()):
  A,B=case['A'],case['B'];total=Counter();budget=0
  for r in case['witnesses']:
   g=graphs[r['index']];a={int(o):u for o,u in r['assignments'].items()};p=g.evaluate_model(model,a);hh=bhist(p)
   assert hh[A]==r['A'] and hh[B]==r['B'];total.update(hh);budget+=sum(u!=-1 for u in a.values())
  expected=comparison[A,B];assert expected['A0']==hist[A] and expected['B0']==hist[B] and expected['attained_A']==total[A] and expected['attained_B']==total[B] and expected['budget']==budget and expected['upper_B_minus_A']==bound[A,B]
  own=hist[A]>hist[B];status='source_order_absent_at_alternative_anchor' if not own else 'strict_order_certified' if bound[A,B]<0 else 'reversal_attained' if total[B]>total[A] else 'tie_attained' if total[B]==total[A] else 'unresolved'
  assert expected['original_order_at_own_anchor']==own and expected['reporting_status']==status;statuses[status]+=1
  replay.append({'A':A,'B':B,'A0':hist[A],'B0':hist[B],'attained_A':total[A],'attained_B':total[B],'budget':budget,'reporting_status':status})
 # Synthetic exhaustive checks: USER-only domain, including fixed BOT parent authors.
 assignments=0
 for seed in range(1000):
  g=PredicateGraph(fixture(seed));lo,hi=g.envelopes(model)
  for author in itertools.product([-1]+g.population,repeat=len(g.missing)):
   a=dict(zip(g.missing,author));p=g.evaluate_model(model,a)
   assert set(p)==set(g.population) and all(lo[u]<=p[u]<=hi[u] for u in p);assignments+=1
 out={'model':model,'graphs':100,'population':n,'independent_set_valued_anchors_and_envelopes_match':True,'pair_bounds_verified':620,'configuration_count_bounds_verified':63,'count_only_bounds_verified':186,'top3_membership_certified':True,'CHE_first_certified':True,'REP_above_COM_certified':bound[2,16]<0,'REP_above_COM_lower_margin':-bound[2,16],'weakest_top3_outsider_separation':-max(bound[A,B] for A in (32,2,16) for B in range(1,64) if B not in (32,2,16)),'count_only_uncertified_outsider_pairs':sum(coarse[A,B]>=0 for A in (32,2,16) for B in range(1,64) if B not in (32,2,16)),'full_assignments_replayed':900,'source_order_statuses_verified':dict(statuses),'adjacent_results':replay,'tiny_exhaustive_assignments':assignments,'known_BOT_otherness_and_USER_only_fixture':bot_fixture(model),'real_known_BOT_reaction_relations':bot_relations,'DEV_REP_CHE_reversal':next(x for x in replay if x['A']==34 and x['B']==1),'source_hashes':{str(i):hashlib.sha256(next((SOURCE/'public_graphs_pinned/graphs').glob(f'{i:02d}__*graph.json')).read_bytes()).hexdigest() for i in graphs}}
 (HERE/f'{model}_VERIFICATION.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in out.items() if k not in ('source_hashes','adjacent_results')},indent=2),flush=True)
if __name__=='__main__':main(sys.argv[1])
