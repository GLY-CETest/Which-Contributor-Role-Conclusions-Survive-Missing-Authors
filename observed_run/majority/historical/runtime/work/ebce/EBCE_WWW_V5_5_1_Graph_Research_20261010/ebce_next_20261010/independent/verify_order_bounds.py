#!/usr/bin/env python3
import hashlib,itertools,json,sys
from collections import Counter
from verify_noncoding_endpoints import IndependentGraph,SOURCE,HERE,fixture,OWN
from verify_ranking_endpoint import RINDEX,bhist
TOP=[32,2,16,48,34,1,50,18,5,63]
def envelopes(g):
 lo={u:set() for u in g.users};hi={u:set() for u in g.users};missing=set(g.missing)
 def direct(o):
  if g.kind[o]=='COMMIT':return 'merger' if o in g.merges else 'developer'
  return OWN.get(g.kind[o])
 for u,o,k in g.edges:
  if u not in lo:continue
  if k=='AUTHORS':
   r=direct(o)
   if r:lo[u].add(r)
   if g.kind[o]=='COMMENT':
    for p in g.parents[o]:
     if g.kind[p] not in OWN:continue
     if p in missing:hi[u].update((OWN[g.kind[p]],'commenter'))
     else:lo[u].add(OWN[g.kind[p]] if u in g.owners[p] else 'commenter')
  if k=='REACTS' and g.kind[o] in set(OWN)|{'COMMENT'}:
   if o in missing:hi[u].add('cheerleader')
   elif u not in g.owners[o]:lo[u].add('cheerleader')
 for o in g.missing:
  r=direct(o)
  if r:
   for u in g.users:hi[u].add(r)
  elif g.kind[o]=='COMMENT':
   for p in g.parents[o]:
    if g.kind[p] not in OWN:continue
    for u in g.users:
     if p in missing:hi[u].update((OWN[g.kind[p]],'commenter'))
     else:hi[u].add(OWN[g.kind[p]] if u in g.owners[p] else 'commenter')
 for u in g.users:hi[u].update(lo[u])
 return lo,hi

def main():
 sys.path.insert(0,str(SOURCE/'structure_budget_analysis'))
 from analyze_structure_budgets import Graph as PriorGraph
 graphs={};floors={};caps={};bases={};sums=Counter();countlo=Counter();counthi=Counter();hist=Counter();n_compare=0
 for p in sorted((SOURCE/'public_graphs_pinned/graphs').glob('*graph.json')):
  i=int(p.name.split('__')[0]);g=IndependentGraph(json.loads(p.read_text())[1]['graphJSON'][1]);b=g.evaluate({o:-1 for o in g.missing});lo,hi=envelopes(g)
  to_mask=lambda d:{u:sum(RINDEX[r] for r in v) for u,v in d.items()}
  bm,f,c=map(to_mask,(b,lo,hi));prior=PriorGraph(p);pf,pc=prior.floor_ceiling('R');assert f==pf and c==pc;n_compare+=len(b)
  graphs[i]=g;bases[i]=b;floors[i]=lo;caps[i]=hi;h=Counter(bm.values());hist.update(h);m=len(g.missing)
  for u in g.users:assert lo[u]<=b[u]<=hi[u]
  for A in range(1,64):
   forced=sum(f[u]==c[u]==A for u in g.users);possible_new=sum(bm[u]!=A and f[u]&~A==0 and A&~c[u]==0 for u in g.users)
   countlo[A]+=h[A]-min(m,h[A]-forced);counthi[A]+=h[A]+min(m,possible_new)
  for A in TOP:
   for B in range(1,64):
    if A==B:continue
    gains=[]
    for u in g.users:
     upper=1 if f[u]&~B==0 and B&~c[u]==0 else -1 if f[u]==c[u]==A else 0
     gains.append(upper-(int(bm[u]==B)-int(bm[u]==A)))
    assert min(gains,default=0)>=0
    sums[A,B]+=h[B]-h[A]+sum(sorted(gains,reverse=True)[:m])
 parent=json.loads((HERE.parent/'analysis/all_order_bounds.json').read_text())
 assert sums==Counter({(r['A'],r['B']):r['upper_B_minus_A'] for r in parent['bounds']})
 for A in range(1,64):assert parent['counts'][str(A)]=={'anchor':hist[A],'lower':countlo[A],'upper':counthi[A]}
 assert all(sums[A,B]<0 for A in (32,2,16) for B in range(1,64) if B not in (32,2,16))
 assert all(sums[32,B]<0 for B in range(1,64) if B!=32)
 # Replay all adjacent witnesses, including the three reversal cases.
 replay=[]
 for case in json.loads((HERE.parent/'analysis/top10_order_witnesses.json').read_text()):
  A,B=case['A'],case['B'];h=Counter();budget=0
  for r in case['witnesses']:
   g=graphs[r['index']];a={int(k):v for k,v in r['assignments'].items()};p=g.evaluate(a);hh=bhist(p);assert hh[A]==r['A'] and hh[B]==r['B'];h.update(hh);budget+=sum(u!=-1 for u in a.values())
  replay.append({'A':A,'B':B,'attained_A':h[A],'attained_B':h[B],'budget':budget,'strict_reversal':h[B]>h[A]})
 # Replay exact minimal-budget files from the parent.
 trims=[]
 for k in (293,294):
  h=Counter();budget=0
  for r in json.loads((HERE.parent/f'analysis/ranking_{k}_assignments.json').read_text()):
   a={int(o):u for o,u in r['assignments'].items()};p=graphs[r['index']].evaluate(a);h.update(bhist(p));budget+=sum(u!=-1 for u in a.values())
  assert budget==k and h[1]-h[34]==k-293
  trims.append({'budget':budget,'DEV':h[1],'REP_CHE':h[34],'margin':h[1]-h[34]})
 # Exact exhaustive envelope checks on tiny graphs.
 assignments=0
 for seed in range(1000):
  g=IndependentGraph(fixture(seed));lo,hi=envelopes(g)
  for author in itertools.product([-1]+g.users,repeat=len(g.missing)):
   p=g.evaluate(dict(zip(g.missing,author)));assert all(lo[u]<=p[u]<=hi[u] for u in g.users);assignments+=1
 out={'independent_population_envelopes_compared':n_compare,'all_parent_envelopes_match':True,'all_620_pair_bounds_match':True,'all_63_configuration_bounds_match':True,'top3_membership_certified':True,'CHE_strictly_first_certified':True,'largest_outsider_bound_by_top3':{str(A):max((sums[A,B],B) for B in range(1,64) if B not in (32,2,16)) for A in (32,2,16)},'CHE_closest_competitor_bound':max((sums[32,B],B) for B in range(1,64) if B!=32),'adjacent_witnesses_replayed':900,'adjacent_results':replay,'minimum_budget_parent_witnesses':trims,'tiny_envelope_assignments':assignments}
 (HERE/'ORDER_BOUND_VERIFICATION.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
