"""Independent local graph reader/evaluator. No upstream imports or network."""
from pathlib import Path
from collections import defaultdict, Counter
import json, hashlib
ROLES=('developer','reporter','merger','reviewer','commenter','cheerleader')
BIT={r:1<<i for i,r in enumerate(ROLES)}
CODING=sum(BIT[r] for r in ('developer','merger','reviewer'))
NONCODING=63^CODING
OWN={'ISSUE':'reporter','PULL':'developer','REVIEW':'reviewer'}
AUTHOR_TYPES=set(OWN)|{'COMMENT','COMMIT'}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def counts(mm):
 vals=list(mm.values())
 return dict(nonempty=sum(bool(m) for m in vals),single=sum(m.bit_count()==1 for m in vals),multi=sum(m.bit_count()>1 for m in vals),coding_and_noncoding=sum(bool(m&CODING) and bool(m&NONCODING) for m in vals))
class Graph:
 def __init__(self,path):
  self.path=Path(path); self.hash=sha(path)
  raw=json.loads(self.path.read_text()); g=raw[1]['graphJSON'][1]
  self.address=g['sortedNodeAddresses']; self.nodes={n['index']:n for n in g['nodes']}
  self.users=tuple(sorted(i for i in self.nodes if self.typ(i) in {'USER','BOT'}))
  self.user_set=set(self.users); self.auth=defaultdict(set); self.raw_auth=defaultdict(set); self.parent=defaultdict(set);self.merged=defaultdict(set)
  self.edges=[]
  for j,e in enumerate(g['edges']):
   s,t,k=e['srcIndex'],e['dstIndex'],e['address'][2]
   if k=='AUTHORS':self.raw_auth[t].add(s)
   if s not in self.nodes or t not in self.nodes:continue
   self.edges.append((j,s,t,k))
   if k=='AUTHORS':self.auth[t].add(s)
   elif k=='HAS_PARENT':self.parent[s].add(t)
   elif k=='MERGED_AS':self.merged[t].add(s)
  self.missing=tuple(sorted(i for i in self.nodes if self.typ(i) in AUTHOR_TYPES and not self.raw_auth[i]))
  self.comparison=set()
  for j,u,t,k in self.edges:
   if u not in self.user_set:continue
   if k=='AUTHORS' and self.typ(t)=='COMMENT':
    self.comparison.update(p for p in self.parent[t] if self.typ(p) in OWN and not self.raw_auth[p])
   elif k=='REACTS' and self.typ(t) in {'ISSUE','PULL','REVIEW','COMMENT'} and not self.raw_auth[t]:self.comparison.add(t)
 def typ(self,i):
  a=self.address[i];return a[3] if a[2]=='USERLIKE' else a[2]
 def direct_role(self,t):
  tt=self.typ(t)
  if tt in OWN:return OWN[tt]
  if tt=='COMMIT':return 'merger' if any(self.typ(p)=='PULL' for p in self.merged[t]) else 'developer'
  return None
 def evaluate(self,completion=None,with_action_counts=False):
  completion=completion or {}
  if any(o not in self.missing or u not in self.user_set and u != -1 for o,u in completion.items()):raise ValueError('completion outside missing-author object / USERLIKE domain')
  auth={o:set(a) for o,a in self.auth.items()}
  for o,u in completion.items():auth[o]={u}
  mm={u:0 for u in self.users}; actions=Counter()
  edges=self.edges+[(None,u,o,'AUTHORS') for o,u in completion.items()]
  for j,u,t,k in edges:
   if u not in self.user_set:continue
   rs=set();tt=self.typ(t)
   if k=='AUTHORS':
    direct=self.direct_role(t)
    if direct:rs.add(direct)
    elif tt=='COMMENT':
     for p in self.parent[t]:
      if self.typ(p) in OWN:rs.add(OWN[self.typ(p)] if u in auth.get(p,set()) else 'commenter')
   elif k=='REACTS' and tt in {'ISSUE','PULL','REVIEW','COMMENT'} and u not in auth.get(t,set()):rs.add('cheerleader')
   for r in rs:mm[u]|=BIT[r];actions[r]+=1
  return (mm,actions) if with_action_counts else mm
 def inventory(self):
  return {'source_path':str(self.path),'source_sha256':self.hash,'users':len(self.users),'baseline_counts':counts(self.evaluate()),'missing_author_nodes':len(self.missing),'missing_types':dict(Counter(self.typ(o) for o in self.missing)),'missing_comparison_objects':len(self.comparison),'comparison_types':dict(Counter(self.typ(o) for o in self.comparison)),'dangling_only_authorship_nodes':sum(bool(self.raw_auth[o]) and not self.auth[o] for o in self.nodes if self.typ(o) in AUTHOR_TYPES),'missing_comments_without_qualifying_parent':sum(self.typ(o)=='COMMENT' and not any(self.typ(p) in OWN for p in self.parent[o]) for o in self.missing),'missing_comment_unknown_parent_links':sum(self.typ(o)=='COMMENT' and p in self.missing and self.typ(p) in OWN for o in self.missing for p in self.parent[o])}
