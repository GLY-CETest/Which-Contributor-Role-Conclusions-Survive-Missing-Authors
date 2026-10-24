#!/usr/bin/env python3
"""Independent set-valued raw-graph reader; no imports of earlier analysis code."""
import csv, hashlib, itertools, json, random
from collections import defaultdict, Counter
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'ebce_www_20261010'
COD={'developer','merger','reviewer'}
NON={'reporter','commenter','cheerleader'}
OWN={'ISSUE':'reporter','PULL':'developer','REVIEW':'reviewer'}
class IndependentGraph:
 def __init__(self,raw):
  self.address=raw['sortedNodeAddresses'];self.present={x['index'] for x in raw['nodes']}
  self.kind={i:self.address[i][3] if self.address[i][2]=='USERLIKE' else self.address[i][2] for i in self.present}
  self.users=sorted(i for i in self.present if self.kind[i] in {'USER','BOT'})
  self.owners=defaultdict(set);self.raw_owners=defaultdict(set);self.parents=defaultdict(set);self.merges=set();self.edges=[]
  for x in raw['edges']:
   a,b,k=x['srcIndex'],x['dstIndex'],x['address'][2]
   if k=='AUTHORS':self.raw_owners[b].add(a)
   if a not in self.present or b not in self.present:continue
   self.edges.append((a,b,k))
   if k=='AUTHORS':self.owners[b].add(a)
   if k=='HAS_PARENT':self.parents[a].add(b)
   if k=='MERGED_AS' and self.kind[a]=='PULL':self.merges.add(b)
  self.missing=sorted(i for i in self.present if self.kind[i] in set(OWN)|{'COMMIT','COMMENT'} and not self.raw_owners[i])
 def evaluate(self,assignment):
  assert set(assignment)==set(self.missing)
  assert all(x==-1 or x in self.users for x in assignment.values())
  owners={i:{assignment[i]} if i in assignment else self.owners[i] for i in self.present}
  roles={u:set() for u in self.users}
  edges=self.edges+[(u,o,'AUTHORS') for o,u in assignment.items()]
  for u,o,k in edges:
   if u not in roles:continue
   typ=self.kind[o]
   if k=='REACTS' and typ in set(OWN)|{'COMMENT'} and u not in owners[o]:roles[u].add('cheerleader')
   if k!='AUTHORS':continue
   if typ in OWN:roles[u].add(OWN[typ])
   if typ=='COMMIT':roles[u].add('merger' if o in self.merges else 'developer')
   if typ=='COMMENT':
    for p in self.parents[o]:
     if self.kind[p] in OWN:roles[u].add(OWN[self.kind[p]] if u in owners[p] else 'commenter')
  return roles
 def endpoints(self):
  outside={o:-1 for o in self.missing};base=self.evaluate(outside)
  assert all(any(self.kind[p] in OWN for p in self.parents[o]) for o in self.missing if self.kind[o]=='COMMENT')
  d=[u for u in self.users if base[u]&NON and not base[u]&COD];empty=[u for u in self.users if not base[u]]
  coding=[o for o in self.missing if self.kind[o] in {'COMMIT','PULL','REVIEW'}]
  noncoding=[o for o in self.missing if self.kind[o] in {'ISSUE','COMMENT'}]
  amin=outside.copy();amax=outside.copy()
  for o,u in zip(coding,d):amin[o]=u
  # Surplus coding objects go to initially empty accounts: same minimum numerator,
  # maximal denominator among the minimum-count completions.
  for o,u in zip(coding[len(d):],empty):amin[o]=u
  for o,u in zip(noncoding,empty):amax[o]=u
  pmin=self.evaluate(amin);pmax=self.evaluate(amax)
  def stats(p):
   return {'dedicated':sum(bool(v&NON) and not v&COD for v in p.values()),'nonempty':sum(bool(v) for v in p.values()),'coding':sum(bool(v&COD) for v in p.values())}
  b,l,h=map(stats,(base,pmin,pmax));q,s,e=len(coding),len(noncoding),len(empty)
  assert l['dedicated']==max(0,len(d)-q)
  assert h['dedicated']==len(d)+min(e,s)
  assert l['nonempty']==b['nonempty']+min(e,max(0,q-len(d)))
  assert h['nonempty']==b['nonempty']+min(e,s)
  assert all((base[u]&COD)<=(pmin[u]&COD) and (base[u]&COD)<=(pmax[u]&COD) for u in self.users)
  return {'baseline':b,'minimum':l,'maximum':h,'population':len(self.users),'empty':e,'coding_missing':q,'noncoding_missing':s,'missing':len(self.missing),'minimum_assignment':amin,'maximum_assignment':amax,'base_roles':base}

def fixture(seed):
 rng=random.Random(seed);kinds=['USER','USER','BOT']
 # Three known objects establish arbitrary baseline direct roles.
 kinds+=['ISSUE','PULL','COMMIT']
 kinds+=rng.choices(['ISSUE','PULL','REVIEW','COMMIT','COMMENT'],k=3)
 addr=[['s','x','USERLIKE',k] if k in {'USER','BOT'} else ['s','x',k] for k in kinds]
 edges=[]
 def edge(a,b,k):edges.append({'srcIndex':a,'dstIndex':b,'address':['s','x',k]})
 for o in (3,4,5):edge(rng.randrange(3),o,'AUTHORS')
 for o in range(3,len(kinds)):
  if kinds[o]=='COMMENT':edge(o,rng.choice([p for p in range(3,len(kinds)) if kinds[p] in OWN]),'HAS_PARENT')
  if kinds[o] in set(OWN)|{'COMMENT'}:
   for u in range(3):
    if rng.random()<.2:edge(u,o,'REACTS')
 # Known comments on potentially missing parents exercise comparison effects.
 for i in range(2):
  o=len(addr);addr.append(['s','x','COMMENT']);edge(rng.randrange(3),o,'AUTHORS');edge(o,rng.choice([p for p in range(3,len(kinds)) if kinds[p] in OWN]),'HAS_PARENT')
 return {'sortedNodeAddresses':addr,'nodes':[{'index':i} for i in range(len(addr))],'edges':edges}

def test_tiny():
 assignments=0
 for seed in range(1000):
  g=IndependentGraph(fixture(seed));out=g.endpoints();ds=[];ps=[];b=out['base_roles'];N=out['baseline']['nonempty'];D=out['baseline']['dedicated'];q=out['coding_missing']
  for author in itertools.product([-1]+g.users,repeat=len(g.missing)):
   p=g.evaluate(dict(zip(g.missing,author)));d=sum(bool(v&NON) and not v&COD for v in p.values());n=sum(bool(v) for v in p.values());ds.append(d);ps.append(Fraction(d,n));assignments+=1
   assert all(not b[u] or p[u] for u in g.users)
   assert all((b[u]&COD)<=(p[u]&COD) for u in g.users)
  assert min(ds)==out['minimum']['dedicated'] and max(ds)==out['maximum']['dedicated']
  assert min(ps)==Fraction(max(0,D-q),N)
  assert max(ps)==Fraction(out['maximum']['dedicated'],out['maximum']['nonempty'])
 return {'fixtures':1000,'assignments':assignments,'all_pass':True}

def main():
 rows=[];certs={};hist=Counter();known_groups=defaultdict(Counter)
 p=SOURCE/'checkpoint/work/bridge12/general_result/noncoding_roles_public/analysis/groups_information.csv'
 for x in csv.DictReader(p.open()):known_groups[x['repo']][frozenset(x['group'].split('-'))]+=int(x['groupSize'])
 for path in sorted((SOURCE/'public_graphs_pinned/graphs').glob('*graph.json')):
  g=IndependentGraph(json.loads(path.read_text())[1]['graphJSON'][1]);a=g.endpoints();i,owner,name,_=path.stem.split('__');repo=owner+'/'+name
  groups=Counter(frozenset(v) for v in a.pop('base_roles').values() if v);assert groups==known_groups[repo]
  hist.update({'-'.join(sorted(k)):v for k,v in groups.items()})
  certs[i]={'source':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'minimum':{str(k):v for k,v in a.pop('minimum_assignment').items()},'maximum':{str(k):v for k,v in a.pop('maximum_assignment').items()}}
  a.update(index=int(i),repo=repo,source_sha256=certs[i]['sha256'])
  rows.append(a)
 totals={k:sum(x[k] for x in rows) for k in ('population','empty','coding_missing','noncoding_missing','missing')}
 totals.update({k:{p:sum(x[k][p] for x in rows) for p in ('dedicated','nonempty','coding')} for k in ('baseline','minimum','maximum')})
 summary={'projects':len(rows),'source_histograms_reproduced':len(rows),'totals':totals,'positive_baseline_projects':sum(x['baseline']['dedicated']>0 for x in rows),'positive_guarantee_projects':sum(x['minimum']['dedicated']>0 for x in rows),'can_reach_zero':[x['repo'] for x in rows if x['baseline']['dedicated']>0 and x['minimum']['dedicated']==0],'fixed_U_baseline':str(Fraction(totals['baseline']['dedicated'],totals['population'])),'fixed_U_minimum':str(Fraction(totals['minimum']['dedicated'],totals['population'])),'fixed_U_maximum':str(Fraction(totals['maximum']['dedicated'],totals['population'])),'pooled_nonempty_minimum':str(Fraction(totals['minimum']['dedicated'],totals['minimum']['nonempty'])),'pooled_nonempty_maximum':str(Fraction(totals['maximum']['dedicated'],totals['maximum']['nonempty'])),'tiny_exhaustive':test_tiny()}
 for name,obj in [('INDEPENDENT_R_ROWS.json',rows),('INDEPENDENT_R_ASSIGNMENTS.json',certs),('INDEPENDENT_R_SUMMARY.json',summary)]:
  (HERE/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
