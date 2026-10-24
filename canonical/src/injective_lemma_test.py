#!/usr/bin/env python3
"""Independent finite oracle for injective missing-object author completions.
Self-written stdlib evaluator; no project or parent implementation imports.
Synthetic checks support implementation, not replace the universal proof.
"""
from pathlib import Path
from collections import defaultdict,Counter
from itertools import product
import argparse,datetime,hashlib,json,random,time
OWN={'PULL':1,'ISSUE':2,'REVIEW':8}
class Raw:
 def __init__(self,raw):
  self.raw=raw;self.addr=raw['sortedNodeAddresses'];self.nodes={n['index'] for n in raw['nodes']};self.kind={i:self.addr[i][3] if self.addr[i][2]=='USERLIKE' else self.addr[i][2] for i in self.nodes}
  self.owners=defaultdict(set);self.raw_owners=defaultdict(set);self.parent=defaultdict(set);self.merge=set();self.edges=[]
  for e in raw['edges']:
   u,o,k=e['srcIndex'],e['dstIndex'],e['address'][2]
   if k=='AUTHORS':self.raw_owners[o].add(u)
   if u not in self.nodes or o not in self.nodes:continue
   self.edges.append((u,o,k))
   if k=='AUTHORS':self.owners[o].add(u)
   elif k=='HAS_PARENT':self.parent[u].add(o)
   elif k=='MERGED_AS' and self.kind[u]=='PULL':self.merge.add(o)
  self.missing=sorted(o for o in self.nodes if self.kind[o] in set(OWN)|{'COMMIT','COMMENT'} and not self.raw_owners[o])
 def population(self,model):return sorted(i for i in self.nodes if self.kind[i]=='USER' or model=='R' and self.kind[i]=='BOT')
 def roles(self,model,a):
  pop=self.population(model);assert set(a)==set(self.missing) and all(u==-1 or u in pop for u in a.values())
  owners={o:{a[o]} if o in a else self.owners[o] for o in self.nodes};roles={u:0 for u in pop}
  for u,o,k in self.edges+[(u,o,'AUTHORS') for o,u in a.items()]:
   if u not in roles:continue
   if k=='AUTHORS':
    if self.kind[o]=='COMMIT':roles[u]|=4 if o in self.merge else 1
    elif self.kind[o] in OWN:roles[u]|=OWN[self.kind[o]]
    elif self.kind[o]=='COMMENT':
     for p in self.parent[o]:
      if self.kind[p] not in OWN:continue
      if u in owners[p]:roles[u]|=OWN[self.kind[p]]
      elif model=='R' or owners[p]:
       if self.kind[p]=='ISSUE' or model=='R':roles[u]|=16
       elif self.kind[p]=='PULL' and model=='P':roles[u]|=8
   elif k=='REACTS' and self.kind[o] in set(OWN)|{'COMMENT'} and u not in owners[o] and (model=='R' or owners[o]):roles[u]|=32
  return roles

def f(mask):return 0 if mask==0 else 1 if mask.bit_count()==1 else -1

def fixture(seed):
 rng=random.Random(seed);kinds=['USER','USER','USER','BOT','ISSUE','PULL','REVIEW','COMMIT']
 kinds+=rng.choices(['ISSUE','PULL','REVIEW','COMMIT','COMMENT'],k=3)
 # Ensure many explicit missing-parent/missing-comment dependencies.
 if seed%3==0:kinds[8:11]=['ISSUE','COMMENT','COMMENT']
 if seed%3==1:kinds[8:11]=['PULL','COMMENT','REVIEW']
 kinds+=['COMMENT','COMMENT','COMMENT']
 addr=[['test','graph','USERLIKE',k,str(i)] if k in {'USER','BOT'} else ['test','graph',k,str(i)] for i,k in enumerate(kinds)]
 ed=[]
 def edge(u,o,k):ed.append({'srcIndex':u,'dstIndex':o,'address':['test','graph',k]})
 for o in range(4,8):edge(rng.randrange(4),o,'AUTHORS')
 for o in range(11,14):edge(rng.randrange(4),o,'AUTHORS')
 candidates=[i for i,k in enumerate(kinds) if k in OWN]
 for o,k in enumerate(kinds):
  if k=='COMMENT':
   edge(o,rng.choice(candidates),'HAS_PARENT')
   if seed%11==0:edge(o,rng.choice(candidates),'HAS_PARENT')
  if k=='COMMIT' and rng.random()<.4:edge(5,o,'MERGED_AS')
  if k in set(OWN)|{'COMMENT'}:
   for u in range(4):
    if rng.random()<.28:edge(u,o,'REACTS')
 # Fixed source multi-author and dangling-only authors do not invalidate lemma.
 if seed%13==0:edge((next(e['srcIndex'] for e in ed if e['dstIndex']==4 and e['address'][2]=='AUTHORS')+1)%4,4,'AUTHORS')
 if seed%17==0:edge(99,10,'AUTHORS')
 return {'sortedNodeAddresses':addr,'nodes':[{'index':i} for i in range(len(kinds))],'edges':ed}

def max_matching(adj):
 matched={}
 def augment(o,seen):
  for u in adj[o]:
   if u in seen:continue
   seen.add(u)
   if u not in matched or augment(matched[u],seen):matched[u]=o;return True
  return False
 for o in adj:augment(o,set())
 return {o:u for u,o in matched.items()}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--fixtures',type=int,default=1000);args=ap.parse_args();assert not args.out.exists();args.out.mkdir(parents=True);started=time.time();counts=Counter();hashes=[]
 for seed in range(args.fixtures):
  g=Raw(fixture(seed));hashes.append(hashlib.sha256(json.dumps(g.raw,sort_keys=True).encode()).hexdigest())
  for model in ['R','T','P']:
   pop=g.population(model);a0={o:-1 for o in g.missing};base=g.roles(model,a0);d0=sum(map(f,base.values()));single={}
   for o in g.missing:
    for u in pop:
     a=a0.copy();a[o]=u;single[o,u]=g.roles(model,a)[u]
   adj={o:[u for u in pop if f(base[u])-f(single[o,u])==2] for o in g.missing};mat=max_matching(adj);a=a0|mat;actual=g.roles(model,a)
   assert sum(map(f,actual.values()))==d0-2*len(mat)
   counts['maximum_loss2_matchings_verified']+=1
   max_injective_loss=0
   all_completions=[]
   for vals in product([-1]+pop,repeat=len(g.missing)):
    a=dict(zip(g.missing,vals));actual=g.roles(model,a);internal=[u for u in vals if u!=-1];loss=d0-sum(map(f,actual.values()));counts['complete_assignments']+=1
    assert loss<=2*len(set(internal))
    injective=len(internal)==len(set(internal));all_completions.append((loss,injective))
    if injective:
     counts['injective_assignments']+=1;max_injective_loss=max(max_injective_loss,loss)
     received={u:o for o,u in a.items() if u!=-1}
     for u in pop:
      expected=single[received[u],u] if u in received else base[u]
      assert actual[u]==expected,(seed,model,a,u,actual[u],expected)
      counts['account_role_equalities']+=1
   m=len(g.missing)
   for loss,injective in all_completions:
    # Distinct-recipient dichotomy includes unused/external objects.
    assert loss<=max(2*(m-1),max_injective_loss) if m else loss==0
    counts['near_budget_dichotomy_checks']+=1
   if d0>2*(m-1) and m:
    assert any(d0-loss<=0 for loss,_ in all_completions)==(d0-max_injective_loss<=0)
    counts['near_budget_exact_decisions']+=1
 rec={'status':'passed','observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'fixtures':args.fixtures,'models':['R','T','P'],'counts':dict(counts),'seconds':round(time.time()-started,3),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'fixture_hash_list_sha256':hashlib.sha256('\n'.join(hashes).encode()).hexdigest(),'scope':'Independent synthetic finite oracle for injective role equality, weight2 matching sufficiency, recipient-locality loss bound and near-budget dichotomy. Not empirical projects, historical MILP, proof of generic exact optimizer, or original source-author recovery.'}
 (args.out/'RESULT.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
if __name__=='__main__':main()
