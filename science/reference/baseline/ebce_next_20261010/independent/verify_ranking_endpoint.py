#!/usr/bin/env python3
from collections import Counter,defaultdict
from pathlib import Path
from fractions import Fraction
import hashlib,itertools,json
from verify_noncoding_endpoints import IndependentGraph,SOURCE,HERE,fixture
DEV=frozenset({'developer'});RC=frozenset({'reporter','cheerleader'})
RINDEX={'developer':1,'reporter':2,'merger':4,'reviewer':8,'commenter':16,'cheerleader':32}
def bhist(profiles):return Counter(sum(RINDEX[r] for r in roles) for roles in profiles.values())
def margin(p):return sum((v==DEV)-(v==RC) for v in p.values())
def main():
 source=json.loads((HERE.parent/'analysis/ranking_witnesses.json').read_text());graphs={};bases={};operations=[];anchor=Counter();combined=Counter();checks=[]
 for record in source:
  i=record['index'];p=next((SOURCE/'public_graphs_pinned/graphs').glob(f'{i:02d}__*graph.json'));assert hashlib.sha256(p.read_bytes()).hexdigest()==record['source_sha256']
  g=IndependentGraph(json.loads(p.read_text())[1]['graphJSON'][1]);base=g.evaluate({o:-1 for o in g.missing});a={int(o):u for o,u in record['assignments'].items()};now=g.evaluate(a)
  graphs[i]=g;bases[i]=base;anchor.update(bhist(base));combined.update(bhist(now))
  selected=[(o,u) for o,u in a.items() if u!=-1];assert len({u for o,u in selected})==len(selected)
  comparison=set()
  for u,o,k in g.edges:
   if u not in base:continue
   if k=='REACTS' and g.kind[o] in {'ISSUE','PULL','REVIEW','COMMENT'}:comparison.add(o)
   if k=='AUTHORS' and g.kind[o]=='COMMENT':comparison.update(p for p in g.parents[o] if g.kind[p] in {'ISSUE','PULL','REVIEW'})
  for o,u in selected:
   assert o not in comparison
   role='merger' if g.kind[o]=='COMMIT' and o in g.merges else 'developer' if g.kind[o] in {'COMMIT','PULL'} else 'reviewer' if g.kind[o]=='REVIEW' else None
   assert role
   assert (not base[u] and role=='developer') or base[u]==RC
   assert now[u]==base[u]|{role}
   assert ((now[u]==DEV)-(now[u]==RC))-((base[u]==DEV)-(base[u]==RC))==1
   operations.append((i,o,u))
  assert margin(now)-margin(base)==len(selected)
  checks.append({'index':i,'operations':len(selected),'distinct_recipients':len(selected),'independent_safe_direct_checks':True,'graph_replay':True})
 expected=json.loads((HERE.parent/'analysis/ranking_summary.json').read_text())
 assert dict(anchor)=={int(k):v for k,v in expected['anchor_histogram'].items()}
 assert dict(combined)=={int(k):v for k,v in expected['attained_histogram'].items()}
 trimmed={};certs={};operations.sort()
 for budget in (293,294):
  aa={i:{o:-1 for o in g.missing} for i,g in graphs.items()}
  for i,o,u in operations[:budget]:aa[i][o]=u
  h=Counter()
  for i,g in graphs.items():h.update(bhist(g.evaluate(aa[i])))
  assert h[1]-h[34]==budget-293
  assert [k for k,v in sorted(((k,v) for k,v in h.items() if k),key=lambda z:(-z[1],z[0]))[:4]]==[32,2,16,48]
  strict_rank=1+sum(v>h[1] for k,v in h.items() if k and k!=1)
  trimmed[str(budget)]={'margin':h[1]-h[34],'DEV':h[1],'REP_CHE':h[34],'DEV_competition_rank':strict_rank,'histogram':dict(h),'graphs_changed':len({i for i,o,u in operations[:budget]})}
  certs[str(budget)]={str(i):{str(o):u for o,u in a.items()} for i,a in aa.items()}
 # Exhaustively check permanent reporter/developer membership and one-unit bound.
 assignments=0
 for seed in range(1000):
  g=IndependentGraph(fixture(seed));b=g.evaluate({o:-1 for o in g.missing})
  for author in itertools.product([-1]+g.users,repeat=len(g.missing)):
   a=dict(zip(g.missing,author));p=g.evaluate(a);k=sum(u!=-1 for u in author)
   assert all(not ('reporter' in b[u]) or 'reporter' in p[u] for u in g.users)
   assert all(not ('developer' in b[u]) or 'developer' in p[u] for u in g.users)
   assert all(((p[u]==DEV)-(p[u]==RC))-((b[u]==DEV)-(b[u]==RC))<=1 for u in g.users)
   assert margin(p)-margin(b)<=k;assignments+=1
 out={'projects_replayed':len(source),'independent_improving_operations':len(operations),'joint_full_witness_margin':combined[1]-combined[34],'all_parent_histograms_match':True,'trimmed_results':trimmed,'tiny_assignments_checking_lower_bound':assignments,'checks':checks}
 (HERE/'RANKING_VERIFICATION.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');(HERE/'INDEPENDENT_MINIMUM_RANKING_CERTIFICATES.json').write_text(json.dumps(certs,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='checks'},indent=2))
if __name__=='__main__':main()
