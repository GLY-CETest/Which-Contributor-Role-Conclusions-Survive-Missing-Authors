from pathlib import Path
import sys,json,hashlib,time,argparse,os
sys.dont_write_bytecode=True
parser=argparse.ArgumentParser(description="New pointwise cross-evaluator check of freshly reconstructed deterministic certificate")
parser.add_argument("--graphs-package",type=Path,default=Path(__file__).resolve().parent.parent/'science')
parser.add_argument("--run",type=Path,required=True)
a=parser.parse_args()
if sys.version_info<(3,10) or not __debug__ or os.environ.get("PYTHONOPTIMIZE"):parser.error("Python >=3.10 and assertions required")
output=a.run/'POINTWISE_MASK_COMPARISON.json'
if output.exists():parser.error("Comparison output must not already exist")
runtime=a.run.resolve()/'runtime';pkg=a.graphs_package.resolve()
receipt=json.loads((a.run/'REPORT.json').read_text())
assert receipt['status']=='passed'
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from independent_tight_budget import Raw
pins=json.loads((pkg/'INPUT_GRAPHS.json').read_text())['graphs']
assert len(pins)==100
for pin in pins:
 p=pkg/'inputs/graphs'/Path(pin['relative_path']).name
 assert p.stat().st_size==pin['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256']
start=time.monotonic();cert=json.loads((runtime/'CANONICAL_CONSTRUCTION.json').read_text());other=json.loads((runtime/'ACCOUNT_ROLES.json').read_text());n=0
for row in cert['rows']:
 g=Raw(pkg/'inputs/graphs'/row['graph'])
 for stage,a in [('anchor',{o:-1 for o in g.missing}),('base',{int(o):u for o,u in row['base_assignment'].items()}),('final',{int(o):u for o,u in row['complete_assignment'].items()})]:
  actor=g.evaluate('R',a);objects={int(u):v for u,v in other[row['graph']][stage].items()}
  assert actor.keys()==objects.keys(),(row['graph'],stage,'population mismatch')
  for u in actor:
   assert actor[u]==objects[u],(row['graph'],stage,u,actor[u],objects[u]);n+=1
assert n==85104
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r={'status':'passed','graphs':len(cert['rows']),'individual_account_stage_masks_compared':n,'errors':0,'seconds':time.monotonic()-start,'scope':'New reproduction check: pointwise comparison of actor-local Raw.evaluate and freshly generated object/edge ACCOUNT_ROLES. The preceding independent checker separately checks histograms and assignments; this additional check does not reinterpret historical logs.','inputs':{p.name:sha(p) for p in [Path(__file__),Path(__file__).resolve().parent/'src/independent_tight_budget.py',runtime/'ACCOUNT_ROLES.json',runtime/'CANONICAL_CONSTRUCTION.json']}}
output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
