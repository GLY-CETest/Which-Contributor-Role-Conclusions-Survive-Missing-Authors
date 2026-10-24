from pathlib import Path
import sys,json,collections,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent.resolve()))
from independent_tight_budget import Raw
ROOT=Path(__file__).resolve().parent
PKG=Path(__import__('os').environ['ROLE_GRAPH_PACKAGE'])
QUOTAS={'netlify/netlify-cms':23,'sindresorhus/np':2,'filamentgroup/tablesaw':1,'pastelsky/bundlephobia':1,'sindresorhus/query-string':1,'angular-translate/angular-translate':19,'ngx-translate/core':7}
rows=[]; total=collections.Counter(); extra=0; pooled=collections.Counter();basepooled=collections.Counter(); manifest=[]
for p in sorted((PKG/'inputs/graphs').glob('*graph.json')):
 g=Raw(p);anchor=g.evaluate('R',{o:-1 for o in g.missing});a={o:-1 for o in g.missing};used=set(); comparisons=set()
 # Missing objects whose author is compared to a fixed counted actor.
 for u in g.population('R'):
  for o,k in g.actions[u]:
   if k=='REACTS' and g.kind[o] in {'ISSUE','PULL','REVIEW','COMMENT'} and o in g.ms:comparisons.add(o)
   elif k=='AUTHORS' and g.kind[o]=='COMMENT':comparisons.update(q for q in g.parents[o] if g.kind[q] in {'ISSUE','PULL','REVIEW'} and q in g.ms)
 def role(o):return (4 if o in g.merged else 1) if g.kind[o]=='COMMIT' else {'PULL':1,'ISSUE':2,'REVIEW':8}.get(g.kind[o],0)
 counts=collections.Counter(); slots=[u for u in sorted(anchor) if anchor[u]==48]
 for r in [1,4,8]:
  for o in g.missing:
   if o in comparisons or role(o)!=r:continue
   if not slots:break
   u=slots.pop(0);a[o]=u;used.add(u);counts[f'base_role{r}']+=1
 slots=[u for u in sorted(anchor) if anchor[u]==32]
 for o in g.missing:
  if o in comparisons or role(o)!=2:continue
  if not slots:break
  u=slots.pop(0);a[o]=u;used.add(u);counts['base_issue']+=1
 base=g.evaluate('R',a);basepooled.update(base.values());old=a.copy()
 local=[]
 repo='/'.join(p.name.split('__')[1:-1]);quota=QUOTAS.get(repo,0)
 for o in g.missing:
  if len(local)>=quota:break
  if g.kind[o]!='ISSUE' or a[o]!=-1:continue
  for u in sorted(anchor):
   if u in used or anchor[u]!=32:continue
   if g.actor('R',u,{o:u},[o])!=34:continue
   a[o]=u;used.add(u);extra+=1;counts['extension_issue']+=1;local.append([o,u]);break
 final=g.evaluate('R',a);pooled.update(final.values());total.update(counts)
 rows.append({'graph':p.name,'graph_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'counts':dict(counts),'anchor_histogram':dict(collections.Counter(anchor.values())),'base_histogram':dict(collections.Counter(base.values())),'final_histogram':dict(collections.Counter(final.values())),'base_assignment':old,'complete_assignment':a,'extension_pairs':local})
result={'counts':dict(total),'base_histogram':dict(basepooled),'final_histogram':dict(pooled),'rows':rows,'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(ROOT/'CANONICAL_QUOTA_CONSTRUCTION.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k!='rows'})
