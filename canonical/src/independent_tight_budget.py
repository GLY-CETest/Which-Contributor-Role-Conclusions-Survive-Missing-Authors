#!/usr/bin/env python3
"""Independent stdlib raw-graph audit of the near-2m majority threshold.
No project modules imported or executed; all output generated in a new directory.
"""
from pathlib import Path
import argparse,collections,hashlib,json,time
OWN={'PULL':1,'ISSUE':2,'REVIEW':8}
ELIG=set(OWN)|{'COMMIT','COMMENT'}
def f(mask): return 0 if not mask else 1 if mask.bit_count()==1 else -1
class Raw:
 def __init__(self,p):
  self.path=p;raw=json.loads(p.read_text())[1]['graphJSON'][1];self.addr=raw['sortedNodeAddresses'];self.nodes={r['index'] for r in raw['nodes']};self.kind={i:(self.addr[i][3] if self.addr[i][2]=='USERLIKE' else self.addr[i][2]) for i in self.nodes}
  self.owners=collections.defaultdict(set);self.parents=collections.defaultdict(set);self.merged=set();self.actions=collections.defaultdict(list);self.raw_authored={e['dstIndex'] for e in raw['edges'] if e['address'][2]=='AUTHORS'}
  for e in raw['edges']:
   u,o=e['srcIndex'],e['dstIndex'];k=e['address'][2]
   if u not in self.nodes or o not in self.nodes:continue
   if k=='AUTHORS':self.owners[o].add(u);self.actions[u].append((o,k))
   if k=='REACTS':self.actions[u].append((o,k))
   if k=='HAS_PARENT':self.parents[u].add(o)
   if k=='MERGED_AS' and self.kind[u]=='PULL':self.merged.add(o)
  self.missing=sorted(o for o in self.nodes if self.kind[o] in ELIG and o not in self.raw_authored);self.ms=set(self.missing)
 def population(self,model):return sorted(u for u in self.nodes if self.kind[u] in ({'USER','BOT'} if model=='R' else {'USER'}))
 def actor(self,model,u,assignment,received):
  def owner(o):return {assignment.get(o,-1)} if o in self.ms else self.owners[o]
  mask=0
  for o,k in self.actions[u]+[(o,'AUTHORS') for o in received]:
   if k=='AUTHORS':
    t=self.kind[o]
    if t=='COMMIT':mask|=4 if o in self.merged else 1
    elif t in OWN:mask|=OWN[t]
    elif t=='COMMENT':
     for p in self.parents[o]:
      t=self.kind[p]
      if t not in OWN:continue
      authors=owner(p)
      if u in authors:mask|=OWN[t]
      elif (model=='R' or authors):
       if t=='ISSUE' or model=='R':mask|=16
       elif model=='P' and t=='PULL':mask|=8
   elif k=='REACTS' and self.kind[o] in set(OWN)|{'COMMENT'}:
    authors=owner(o)
    if u not in authors and (model=='R' or authors):mask|=32
  return mask
 def evaluate(self,model,a):
  pop=self.population(model);assert set(a)==self.ms;assert all(u==-1 or u in pop for u in a.values());got=collections.defaultdict(list)
  for o,u in a.items():got[u].append(o)
  return {u:self.actor(model,u,a,got[u]) for u in pop}
def maximum_matching(adj):
 owner={}
 def push(o,seen):
  for u in adj[o]:
   if u in seen:continue
   seen.add(u)
   if u not in owner or push(owner[u],seen):owner[u]=o;return True
  return False
 for o in sorted(adj,key=lambda o:(len(adj[o]),o)):push(o,set())
 return {o:u for u,o in owner.items()}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--ids',type=int,nargs='+',default=[29,66]);ap.add_argument('--models',nargs='+',default=['T']);a=ap.parse_args();assert not a.out.exists();a.out.mkdir(parents=True);start=time.time();pins=json.loads((a.package/'INPUT_GRAPHS.json').read_text())['graphs'];result=[]
 for idx,model in [(i,j) for i in a.ids for j in a.models]:
  p=next((a.package/'inputs/graphs').glob(f'{idx:02d}__*'));pin=next(x for x in pins if Path(x['relative_path']).name==p.name);assert len(p.read_bytes())==pin['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256'];g=Raw(p);pop=g.population(model);anchor=g.evaluate(model,{o:-1 for o in g.missing});D0=sum(map(f,anchor.values()));edges={};detailed=[]
  for o in g.missing:
   losses={u:f(anchor[u])-f(g.actor(model,u,{o:u},[o])) for u in pop};edges[o]=[u for u,v in losses.items() if v==2]
   detailed.append({'object':o,'kind':g.kind[o],'address':g.addr[o],'parent_objects':sorted(g.parents[o]),'maximum_single_object_loss':max(losses.values()),'loss_histogram':dict(sorted(collections.Counter(losses.values()).items())),'loss_two_accounts':edges[o]})
  matching=maximum_matching(edges);assignment={o:matching.get(o,-1) for o in g.missing};final=g.evaluate(model,assignment);D=sum(map(f,final.values()));assert D==D0-2*len(matching)
  m=len(g.missing);sum_individual_max=sum(max(0,row['maximum_single_object_loss']) for row in detailed);upper_loss=max(2*(m-1),sum_individual_max) if m else 0
  record={'graph':p.name,'sha256':pin['sha256'],'model':model,'population':len(pop),'m':m,'D0':D0,'anchor_counts':dict(collections.Counter(anchor.values())),'near_budget_condition':D0>2*(m-1),'maximum_weight2_matching_size':len(matching),'attained_D':D,'matched_complete_assignment':{str(o):u for o,u in assignment.items()},'single_object_max_sum':sum_individual_max,'universal_loss_upper_bound':upper_loss,'derived_D_lower':D0-upper_loss,'bound_proof':'If <=m-1 distinct recipients, loss<=2(m-1). Otherwise all m objects have distinct counted recipients, so each recipient sees exactly its one-object change; loss<=sum_o max(0,max_u single_object_loss). Other changed object authors remain different from this actor. This dichotomy covers every completion.','objects':detailed}
  result.append(record);print({k:v for k,v in record.items() if k not in ['objects','matched_complete_assignment','anchor_counts','bound_proof']},flush=True)
 receipt={'status':'passed','source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'seconds':time.time()-start,'independent_implementation':'Raw JSON + own actor-local evaluator; no project import/execution','results':result};(a.out/'RESULTS.json').write_text(json.dumps(receipt,indent=2)+'\n')
if __name__=='__main__':main()
