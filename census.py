from pathlib import Path
import argparse,json,collections,hashlib
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
root=Path(__file__).resolve().parent; counts=collections.Counter();rows=[]
for pin in json.loads((root/'science/INPUT_GRAPHS.json').read_text())['graphs']:
 p=root/'science/inputs/graphs'/Path(pin['relative_path']).name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256']
 nodes=json.loads(p.read_text())[1]['graphJSON'][1]['sortedNodeAddresses']; c=collections.Counter()
 for x in nodes:
  if x[:3]==['sourcecred','github','USERLIKE']:c[x[3]]+=1
  if x[:3]==['sourcecred','github','REPO']:c['REPO']+=1
 counts.update(c);rows.append({'graph':p.name,**c})
assert dict(counts)=={'USER':28324,'BOT':44,'REPO':100},counts
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps({'population_counts':dict(counts),'R':counts['USER']+counts['BOT'],'T_P':counts['USER'],'rows':rows},indent=2)+'\n')
