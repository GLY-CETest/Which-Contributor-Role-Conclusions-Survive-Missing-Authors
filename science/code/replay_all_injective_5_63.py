"""One all-external injective-subdomain matching diagnostic; no weighted solver."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json,hashlib,argparse
sys.dont_write_bytecode=True
from injective_raw import Raw,maximum_matching
ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();pkg=args.package.resolve();out=args.out.resolve();assert __debug__ and not out.exists() and pkg not in out.parents and pkg!=out;out.mkdir(parents=True);rows=[];hist=Counter();gains=Counter();matched=0;covers=0
pins={Path(x['relative_path']).name:x for x in json.loads((pkg/'INPUT_GRAPHS.json').read_text())['graphs']};assert len(pins)==100 and len(list((pkg/'inputs/graphs').glob('*graph.json')))==100
for p in sorted((pkg/'inputs/graphs').glob('*graph.json')):
 pin=pins[p.name];assert p.stat().st_size==pin['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256']
 g=Raw(p);a={o:-1 for o in g.missing};base=g.evaluate('R',a);hist.update(base.values());edges=[];adj={}
 for o in g.missing:
  good=[]
  for u,b in base.items():
   z=g.actor('R',u,{o:u},[o]);v=(int(z==63)-int(z==5))-(int(b==63)-int(b==5))
   if v>0:good.append(u);edges.append({'object':o,'recipient':u,'gain':v,'before':b,'after':z});gains[v]+=1
  if good:adj[o]=good
 if any(e['gain']!=1 for e in edges):
  (out/'NONUNIT_EDGE.json').write_text(json.dumps({'graph':p.name,'edges':[e for e in edges if e['gain']!=1]},indent=2)+'\n');raise RuntimeError('Nonunit positive edge; stop before weighted optimization')
 mat=maximum_matching(adj);rev={u:o for o,u in mat.items()};L=set(adj)-set(mat);R=set();q=list(L)
 for o in q:
  for u in adj[o]:
   if mat.get(o)==u or u in R:continue
   R.add(u)
   if u in rev and rev[u] not in L:L.add(rev[u]);q.append(rev[u])
 cl=set(adj)-L;assert all(o in cl or u in R for o,us in adj.items() for u in us);assert len(cl)+len(R)==len(mat);matched+=len(mat);covers+=len(cl)+len(R)
 rows.append({'graph':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'anchor_histogram':dict(Counter(base.values())),'matching':mat,'positive_edges':edges,'left_object_cover':sorted(cl),'right_recipient_cover':sorted(R),'matching_size':len(mat)})
r={'A':5,'B':63,'anchor_histogram':dict(hist),'anchor_B_minus_A':hist[63]-hist[5],'positive_gain_histogram':dict(gains),'maximum_injective_gain':matched,'sum_cover_sizes':covers,'best_injective_B_minus_A':hist[63]-hist[5]+matched,'graphs':rows,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':'All-external anchor, all missing objects, all legal R recipients, positive single-object edges; all weight1. Matching plus equal-size vertex covers certifies maximum injective-subdomain gain. Not full-domain bound; noninjective coassignment untested.'};(out/'RESULT.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ['graphs','anchor_histogram']},indent=2))
