"""Retained independent object/edge evaluator from verify_meteor.py; no CLI side effects."""
from collections import defaultdict,Counter
import json
OWN={'ISSUE':'reporter','PULL':'developer','REVIEW':'reviewer'}
class Graph:
 def __init__(self,path):
  self.path=path;self.raw=json.loads(path.read_text())[1]['graphJSON'][1];self.addr=self.raw['sortedNodeAddresses'];self.present={n['index'] for n in self.raw['nodes']};self.kind={i:self.addr[i][3] if self.addr[i][2]=='USERLIKE' else self.addr[i][2] for i in self.present}
  self.auth=defaultdict(set);self.rawauth=defaultdict(set);self.parent=defaultdict(set);self.merged=set();self.edges=[]
  for e in self.raw['edges']:
   a,b,k=e['srcIndex'],e['dstIndex'],e['address'][2]
   if k=='AUTHORS':self.rawauth[b].add(a)
   if a not in self.present or b not in self.present:continue
   self.edges.append((a,b,k))
   if k=='AUTHORS':self.auth[b].add(a)
   elif k=='HAS_PARENT':self.parent[a].add(b)
   elif k=='MERGED_AS' and self.kind[a]=='PULL':self.merged.add(b)
  self.missing=sorted(o for o in self.present if self.kind[o] in set(OWN)|{'COMMIT','COMMENT'} and not self.rawauth[o])
 def eval(self,model,a):
  pop={u for u in self.present if self.kind[u] in ({'USER','BOT'} if model=='R' else {'USER'})};assert set(a)==set(self.missing);assert all(v==-1 or v in pop for v in a.values())
  authors={o:({a[o]} if o in a else self.auth[o]) for o in self.present};roles={u:set() for u in pop}
  for u,o,edge in self.edges+[(u,o,'AUTHORS') for o,u in a.items()]:
   if u not in roles:continue
   if edge=='AUTHORS':
    if self.kind[o] in OWN:roles[u].add(OWN[self.kind[o]])
    elif self.kind[o]=='COMMIT':roles[u].add('merger' if o in self.merged else 'developer')
    elif self.kind[o]=='COMMENT':
     for p in self.parent[o]:
      if self.kind[p] not in OWN:continue
      if u in authors[p]:roles[u].add(OWN[self.kind[p]])
      elif model=='R' or authors[p]:
       if model=='R' or self.kind[p]=='ISSUE':roles[u].add('commenter')
       elif model=='P' and self.kind[p]=='PULL':roles[u].add('reviewer')
   elif edge=='REACTS' and self.kind[o] in set(OWN)|{'COMMENT'} and u not in authors[o] and (model=='R' or authors[o]):roles[u].add('cheerleader')
  return roles
 def stats(self,p):
  s=sum(len(v)==1 for v in p.values());m=sum(len(v)>1 for v in p.values());return {'population':len(p),'S':s,'M':m,'N':s+m,'D':s-m,'histogram':dict(Counter('-'.join(sorted(v)) for v in p.values()))}
