#!/usr/bin/env python3
import itertools,json
from collections import Counter
from verify_predicate_ranking import PredicateGraph,HERE,ROOT,SOURCE,fixture,RINDEX
from verify_noncoding_endpoints import IndependentGraph,COD,NON
from verify_order_bounds import envelopes as renvelopes

def calc(model,g):
 pop=g.users if model=='R' else g.population
 ev=(lambda a:g.evaluate(a)) if model=='R' else (lambda a:g.evaluate_model(model,a))
 lo,hi=renvelopes(g) if model=='R' else g.envelopes(model)
 outside={o:-1 for o in g.missing};base=ev(outside);m=len(g.missing)
 h=Counter(frozenset(v) for v in base.values());A=frozenset({'commenter'});B=frozenset({'commenter','cheerleader'});gains=Counter()
 for u,x in base.items():
  f=1 if lo[u]<=B<=hi[u] else -1 if lo[u]==hi[u]==A else 0
  gains[f-((x==B)-(x==A))]+=1
 k2=min(m,gains[2]);k1=min(m-k2,gains[1]);loss=2*k2+k1
 nc=lambda s:bool(s&NON) and not(s&COD)
 q0=sum(nc(x) for x in base.values());forced=sum(bool(lo[u]&NON) and not(hi[u]&COD) for u in base);possible=sum(not(lo[u]&COD) and bool(hi[u]&NON) for u in base)
 qlo=max(0,q0-m,forced);qhi=min(len(base),q0+m,possible)
 coding=[o for o in g.missing if g.kind[o] in {'COMMIT','PULL','REVIEW'}];targets=[u for u in pop if nc(base[u])];a=outside.copy()
 for o,u in zip(coding,targets):a[o]=u
 attained=sum(nc(x) for x in ev(a).values());assert qlo<=attained<=qhi
 row={'m':m,'COM0':h[A],'COM_CHE0':h[B],'initial_margin':h[A]-h[B],'gain2_accounts':gains[2],'gain1_accounts':gains[1],'gain0_accounts':gains[0],'selected_gain2':k2,'selected_gain1':k1,'maximum_margin_loss':loss,'certified_margin':h[A]-h[B]-loss,'Q0':q0,'Q_lower_bound':qlo,'Q_upper_bound':qhi,'Q_attained_lower':attained,'Q_role_forced':forced,'Q_role_possible':possible}
 return row,a,(base,lo,hi,ev)

def main():
 result={};certs={}
 for model in ('R','T','P'):
  parent=json.loads((HERE.parent/f'{model}_WEAKEST_DECOMPOSITION.json').read_text());expected={r['index']:r for r in parent['rows']};rows=[];total=Counter();certs[model]={}
  for path in sorted((SOURCE/'public_graphs_pinned/graphs').glob('*graph.json')):
   i=int(path.name.split('__')[0]);raw=json.loads(path.read_text())[1]['graphJSON'][1];g=IndependentGraph(raw) if model=='R' else PredicateGraph(raw);row,a,_=calc(model,g)
   for k,v in row.items():assert v==expected[i][k],(model,i,k,v,expected[i][k])
   rows.append(row);total.update(row);certs[model][str(i)]={str(o):u for o,u in a.items()}
  assert dict(total)==parent['totals']
  for flag,key in ((False,'without_missing_totals'),(True,'with_missing_totals')):
   assert {k:sum(r[k] for r in rows if (r['m']>0)==flag) for k in parent[key]}==parent[key]
  assignments=0
  for seed in range(1000):
   g=IndependentGraph(fixture(seed)) if model=='R' else PredicateGraph(fixture(seed));r,a,(base,lo,hi,ev)=calc(model,g);pop=g.users if model=='R' else g.population
   for authors in itertools.product([-1]+pop,repeat=len(g.missing)):
    a=dict(zip(g.missing,authors));p=ev(a);q=sum(bool(s&NON) and not(s&COD) for s in p.values())
    assert r['Q_lower_bound']<=q<=r['Q_upper_bound']
    # CHE may disappear on self-attribution but is never newly acquired.
    assert all('cheerleader' not in p[u] or 'cheerleader' in base[u] for u in pop)
    assignments+=1
  result[model]={'graphs_verified':100,'all_decomposition_fields_match':True,'all_NC_bounds_match':True,'NC_attained_candidate_replayed_and_saved':True,'initial_COM_minus_COM_CHE_margin':total['initial_margin'],'certified_margin_loss_upper_bound':total['maximum_margin_loss'],'certified_margin_lower_bound':total['certified_margin'],'gain2_accounts':total['gain2_accounts'],'Q0':total['Q0'],'Q_safe_lower_bound':total['Q_lower_bound'],'Q_safe_upper_bound':total['Q_upper_bound'],'Q_attained_low_candidate':total['Q_attained_lower'],'NC_bounds_claimed_sharp':False,'exhaustive_tiny_assignments':assignments}
 (HERE/'WEAKEST_DECOMPOSITION_VERIFICATION.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');(HERE/'NC_LOW_CANDIDATE_ASSIGNMENTS.json').write_text(json.dumps(certs,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
