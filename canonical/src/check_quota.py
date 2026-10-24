from pathlib import Path
import json,hashlib,importlib.util,collections
out=Path(__file__).resolve().parent;src=Path('.');pkg=Path(__import__('os').environ['ROLE_GRAPH_PACKAGE'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads((src/'CANONICAL_CONSTRUCTION.json').read_text());new=json.loads((src/'CANONICAL_QUOTA_CONSTRUCTION.json').read_text());assert old['rows']==new['rows'];assert all(old[k]==new[k] for k in ['counts','base_histogram','final_histogram']);assert new['code_sha256']==sha(src/'reconstruct_quotas.py')
oracle=Path('injective_lemma_test.py');spec=importlib.util.spec_from_file_location('oracle',oracle);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
roles=json.loads((out/'ACCOUNT_ROLES.json').read_text());rows={x['graph']:x for x in new['rows']};given=json.loads((src/'EXTENSION_DEGREE_CERTIFICATE.json').read_text());res=[]
quotas={'netlify/netlify-cms':23,'sindresorhus/np':2,'filamentgroup/tablesaw':1,'pastelsky/bundlephobia':1,'sindresorhus/query-string':1,'angular-translate/angular-translate':19,'ngx-translate/core':7}
assert len(given)==len(quotas)==7
for d in given:
 name=d['graph'];repo='/'.join(name.split('__')[1:-1]);requested=quotas[repo];p=pkg/'inputs/graphs'/name;assert sha(p)==rows[name]['graph_sha256'];g=mod.Raw(json.loads(p.read_text())[1]['graphJSON'][1]);a={int(k):v for k,v in rows[name]['base_assignment'].items()};used=set(a.values())-{-1};free=[int(u) for u,m in roles[name]['anchor'].items() if m==32 and int(u) not in used];issues=[o for o in g.missing if g.kind[o]=='ISSUE' and a[o]==-1];w=collections.defaultdict(set)
 for u,o,k in g.edges:
  if k=='REACTS' and g.kind[o] in set(mod.OWN)|{'COMMENT'} and u not in g.owners[o]:w[u].add(o)
 adj={o:[u for u in sorted(free) if w[u]-{o}] for o in issues};degree=min(len(x) for x in adj.values());actual={'graph':name,'q':len(issues),'che_free':len(free),'min_degree':degree,'requested':requested,'greedy_guarantee':degree>=requested};assert actual==d;assert len(issues)>=requested
 assigned=set();pairs=[]
 for o in issues[:requested]:
  u=next(u for u in adj[o] if u not in assigned);assigned.add(u);pairs.append([o,u])
 assert pairs==rows[name]['extension_pairs'];res.append(actual)
assert sum(x['requested'] for x in res)==54
result={'status':'PASS','errors':0,'all_100_rows_identical':True,'degree_rows_independently_recomputed':res,'source_hashes':{p.name:sha(p) for p in [Path(__file__),src/'reconstruct_quotas.py',src/'CANONICAL_QUOTA_CONSTRUCTION.json',src/'EXTENSION_DEGREE_CERTIFICATE.json',oracle]},'guarantee':'At selection j<=requested, at most j-1 eligible accounts have already been used; min_degree>=requested therefore leaves an eligible unused account for each of the first requested missing Issues. Each graph also has q>=requested. All chosen recipients are distinct from base recipients and from one another.'};(out/'QUOTA_RESULT.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
