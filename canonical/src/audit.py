from pathlib import Path
import json, hashlib, collections, importlib.util, time
C=collections.Counter
root=Path.cwd(); out=Path(__file__).resolve().parent
oracle=root/'injective_lemma_test.py'
spec=importlib.util.spec_from_file_location('object_oracle',oracle); mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
pkg=Path(__import__('os').environ['ROLE_GRAPH_PACKAGE'])
certpath=root/'CANONICAL_CONSTRUCTION.json'; cert=json.loads(certpath.read_text());pins_path=pkg/'INPUT_GRAPHS.json'; pins=json.loads(pins_path.read_text()); pinmap={Path(x['relative_path']).name:x for x in pins['graphs']}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert len(pinmap)==100 and set(pinmap)=={x.name for x in (pkg/'inputs/graphs').glob('*graph.json')}
rows=[]; hist={s:C() for s in ['anchor','base','final']};trans={s:C() for s in ['anchor_base','base_final','anchor_final']};tot=C();missing_types=C();eligible=C(); node_types=C(); extra=0; role_records={}; start=time.time()
for path, crow in zip(sorted((pkg/'inputs/graphs').glob('*graph.json')),cert['rows']):
 assert path.name==crow['graph']; pin=pinmap[path.name]; assert path.stat().st_size==pin['bytes'] and sha(path)==pin['sha256']==crow['graph_sha256']
 raw=json.loads(path.read_text())[1]['graphJSON'][1];g=mod.Raw(raw);pop=g.population('R');popset=set(pop);node_types.update(g.kind.values()); missing_types.update(g.kind[o] for o in g.missing);eligible.update(g.kind[o] for o in g.nodes if g.kind[o] in mod.OWN or g.kind[o] in {'COMMIT','COMMENT'})
 assert all(len(g.raw_owners[o])<=1 for o in g.nodes if g.kind[o] in mod.OWN or g.kind[o] in {'COMMIT','COMMENT'})
 assert all(g.raw_owners[o]==g.owners[o] for o in g.nodes if g.kind[o] in mod.OWN or g.kind[o] in {'COMMIT','COMMENT'})
 anchor_a={o:-1 for o in g.missing};base_a={int(k):v for k,v in crow['base_assignment'].items()};final_a={int(k):v for k,v in crow['complete_assignment'].items()}
 for a in [base_a,final_a]:
  assert set(a)==set(g.missing) and all(u==-1 or u in popset for u in a.values());ins=[u for u in a.values() if u!=-1];assert len(ins)==len(set(ins))
 masks={s:g.roles('R',a) for s,a in [('anchor',anchor_a),('base',base_a),('final',final_a)]}
 for s,roles in masks.items():
  assert set(roles)==popset;hh=C(roles.values());assert hh==C({int(k):v for k,v in crow[s+'_histogram'].items()});hist[s].update(hh)
 for label,s,t in [('anchor_base','anchor','base'),('base_final','base','final'),('anchor_final','anchor','final')]:trans[label].update((masks[s][u],masks[t][u]) for u in pop)
 # Independent deterministic selection, from object-owned sets and valid edges.
 compare=set(); reaction_witnesses=collections.defaultdict(set)
 for u,o,k in g.edges:
  if u not in popset:continue
  if k=='REACTS' and g.kind[o] in set(mod.OWN)|{'COMMENT'}:
   if o in anchor_a:compare.add(o)
   if u not in g.owners[o]:reaction_witnesses[u].add(o)
  if k=='AUTHORS' and g.kind[o]=='COMMENT':compare.update(p for p in g.parent[o] if g.kind[p] in mod.OWN and p in anchor_a)
 role=lambda o: (4 if o in g.merge else 1) if g.kind[o]=='COMMIT' else mod.OWN.get(g.kind[o],0)
 a=anchor_a.copy();used=set();counts=C();slots=[u for u in pop if masks['anchor'][u]==48]
 for r in [1,4,8]:
  for o in g.missing:
   if o in compare or role(o)!=r:continue
   if not slots:break
   u=slots.pop(0);a[o]=u;used.add(u);counts['base_role'+str(r)]+=1
 slots=[u for u in pop if masks['anchor'][u]==32]
 for o in g.missing:
  if o in compare or role(o)!=2:continue
  if not slots:break
  u=slots.pop(0);a[o]=u;used.add(u);counts['base_issue']+=1
 assert a==base_a
 local=[]
 for o in g.missing:
  if extra>=54:break
  if g.kind[o]!='ISSUE' or a[o]!=-1:continue
  for u in pop:
   if u in used or masks['anchor'][u]!=32:continue
   # An anchor reactor-only account gains reporter. It retains reactor iff
   # it has any previously qualifying reaction to an object other than o.
   if not reaction_witnesses[u]-{o}:continue
   a[o]=u;used.add(u);extra+=1;counts['extension_issue']+=1;local.append([o,u]);break
 assert a==final_a and local==crow['extension_pairs'] and counts==C(crow['counts']);tot.update(counts)
 assert all(masks['anchor'][u]==masks['final'][u] for u in popset-used)
 rows.append({'graph':path.name,'sha256':sha(path),'population':len(pop),'missing':len(g.missing),'base_internal':sum(u!=-1 for u in base_a.values()),'final_internal':len(used),'counts':dict(counts)})
 role_records[path.name]={s:{str(u):v for u,v in rr.items()} for s,rr in masks.items()}
assert sum(missing_types.values())==3037;assert tot==C(cert['counts'])
for s in ['base','final']:assert hist[s]==C({int(k):v for k,v in cert[s+'_histogram'].items()})
(out/'ACCOUNT_ROLES.json').write_text(json.dumps(role_records,sort_keys=True))
res={'status':'PASS','graphs':len(rows),'missing':sum(missing_types.values()),'missing_types':dict(missing_types),'eligible_types':dict(eligible),'node_types':dict(node_types),'counts':dict(tot),'stage_totals':{s:{'population':sum(h.values()),'roleless':h[0],'single':sum(n for m,n in h.items() if m.bit_count()==1),'multiple':sum(n for m,n in h.items() if m.bit_count()>1),'histogram':dict(sorted(h.items()))} for s,h in hist.items()},'transitions':{s:{str(a)+'->'+str(b):n for (a,b),n in sorted(h.items())} for s,h in trans.items()},'errors':0,'source_hashes':{p.name:sha(p) for p in [Path(__file__).resolve(),oracle,root/'independent_tight_budget.py',root/'reconstruct.py',certpath,pins_path]},'upstream_commit':pins['commit'],'account_roles_sha256':sha(out/'ACCOUNT_ROLES.json'),'rows':rows,'seconds':time.time()-start}
(out/'RESULT.json').write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items() if k!='rows'},indent=2))
