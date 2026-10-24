#!/usr/bin/env python3
from collections import Counter
import itertools,json,hashlib
from verify_noncoding_endpoints import IndependentGraph,HERE,SOURCE
from verify_ranking_endpoint import bhist

def main():
 expected=json.loads((HERE.parent/'analysis/coarse_rank_baseline.json').read_text());actual=Counter()
 for p in sorted((SOURCE/'public_graphs_pinned/graphs').glob('*graph.json')):
  g=IndependentGraph(json.loads(p.read_text())[1]['graphJSON'][1]);h=bhist(g.evaluate({o:-1 for o in g.missing}));n=len(g.users);m=len(g.missing)
  for A in (32,2,16):
   for B in range(1,64):
    if A==B:continue
    # Explicit account gain multiset, independent of the clipped algebraic formula.
    gains=[2]*h[A]+[1]*(n-h[A]-h[B])+[0]*h[B]
    assert len(gains)==n
    actual[A,B]+=h[B]-h[A]+sum(gains[:m])
 target=Counter({(r['A'],r['B']):r['upper_B_minus_A'] for r in expected['all_bounds']});assert actual==target
 tests=0
 for n in range(0,8):
  for a in range(n+1):
   for b in range(n-a+1):
    gains=[2]*a+[0]*b+[1]*(n-a-b)
    for m in range(n+3):
     brute=max(sum(g for g,use in zip(gains,sel) if use) for sel in itertools.product((False,True),repeat=n) if sum(sel)<=m)
     formula=2*min(m,a)+min(max(0,m-a),n-a-b)
     assert brute==formula;tests+=1
 unc=[{'A':a,'B':b,'upper_B_minus_A':v} for (a,b),v in actual.items() if b not in (32,2,16) and v>=0]
 assert unc==expected['uncertified_top3_outsider_pairs'] and len(unc)==7
 out={'graphs_independently_replayed':100,'pair_bounds_verified':len(actual),'explicit_gain_multiset_matches_parent':True,'exhaustive_count_only_relaxation_cases':tests,'top3_membership_certified_by_count_only':False,'uncertified_outsider_pairs':unc}
 (HERE/'COUNT_ONLY_BASELINE_VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
