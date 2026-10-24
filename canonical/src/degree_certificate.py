"""Recompute extension degree certificate with constructor's raw reader."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent.resolve()))
from independent_tight_budget import Raw
out=Path(__file__).resolve().parent
pkg=Path(__import__('os').environ['ROLE_GRAPH_PACKAGE'])
cert=json.loads((out/'CANONICAL_QUOTA_CONSTRUCTION.json').read_text()); result=[]
for row in cert['rows']:
 quota=len(row['extension_pairs'])
 if not quota: continue
 g=Raw(pkg/'inputs/graphs'/row['graph']);a={int(k):v for k,v in row['base_assignment'].items()}
 anchor=g.evaluate('R',{o:-1 for o in g.missing});used=set(a.values())-{-1}
 free=[u for u,m in anchor.items() if m==32 and u not in used]
 issues=[o for o in g.missing if g.kind[o]=='ISSUE' and a[o]==-1]
 degree=min(sum(g.actor('R',u,{o:u},[o])==34 for u in free) for o in issues)
 result.append({'graph':row['graph'],'q':len(issues),'che_free':len(free),'min_degree':degree,'requested':quota,'greedy_guarantee':degree>=quota})
assert result==json.loads((out/'EXPECTED_EXTENSION_DEGREES.json').read_text())
(out/'EXTENSION_DEGREE_CERTIFICATE.json').write_text(json.dumps(result,indent=2))
print('PASS: seven degree rows independently regenerated from raw data using actor-local reader')
