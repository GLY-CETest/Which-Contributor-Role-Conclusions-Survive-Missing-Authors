#!/usr/bin/env python3
import json,itertools
from pathlib import Path
from fractions import Fraction
from verify_noncoding_endpoints import IndependentGraph,COD,NON,SOURCE,HERE,fixture

def main():
 results=json.loads((HERE.parent/'analysis/results.json').read_text());checks=[]
 for row in results:
  i=row['index'];p=next((SOURCE/'public_graphs_pinned/graphs').glob(f'{i:02d}__*graph.json'));g=IndependentGraph(json.loads(p.read_text())[1]['graphJSON'][1]);c=json.loads((HERE.parent/f'analysis/witnesses/{i:02d}.json').read_text());r=g.endpoints()
  assert r['baseline']['dedicated']==row['Q0'] and r['baseline']['nonempty']==row['N0'] and len(g.users)==row['U']
  for key,stat,theory in [('minimum_candidate','minimum_stats',row['role_lower']),('maximum_candidate','maximum_stats',row['role_upper'])]:
   a={int(k):v for k,v in c[key].items()};out=g.evaluate(a);q=sum(bool(v&NON) and not v&COD for v in out.values());n=sum(bool(v) for v in out.values());u=len(out)
   assert q==theory and {'Q':q,'N':n,'U':u}==c[stat]
  checks.append({'index':i,'full_parent_witnesses_replayed':2,'Qmin':r['minimum']['dedicated'],'Qmax':r['maximum']['dedicated']})
 # Independently enumerate feasible aggregate (Q,N) pairs for toy products.
 pairs=0
 for seed in range(0,200,2):
  graphs=[IndependentGraph(fixture(seed+j)) for j in (0,1)];feasible=[];theory=[]
  for g in graphs:
   t=g.endpoints();theory.append(t);states=set()
   for a in itertools.product([-1]+g.users,repeat=len(g.missing)):
    roles=g.evaluate(dict(zip(g.missing,a)));states.add((sum(bool(v&NON) and not v&COD for v in roles.values()),sum(bool(v) for v in roles.values())))
   feasible.append(states)
  actual=[Fraction(a[0]+b[0],a[1]+b[1]) for a,b in itertools.product(*feasible)]
  lo=Fraction(sum(t['minimum']['dedicated'] for t in theory),sum(t['minimum']['nonempty'] for t in theory));hi=Fraction(sum(t['maximum']['dedicated'] for t in theory),sum(t['maximum']['nonempty'] for t in theory))
  assert min(actual)==lo and max(actual)==hi;pairs+=1
 out={'parent_projects':len(checks),'parent_certificates_replayed':2*len(checks),'all_endpoint_rows_match':True,'pooled_toy_product_tests':pairs,'all_pooled_tests_pass':True,'checks':checks}
 (HERE/'PARENT_CERTIFICATE_VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='checks'},indent=2))
if __name__=='__main__':main()
