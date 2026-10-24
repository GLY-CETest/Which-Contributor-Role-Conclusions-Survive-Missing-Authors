from pathlib import Path
import json,hashlib,collections,argparse
ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();package=args.package.resolve();out=args.out.resolve();assert __debug__ and not out.exists() and package not in out.parents and out!=package;out.mkdir(parents=True)
pins=json.loads((package/'INPUT_GRAPHS.json').read_text())['graphs'];missing=collections.defaultdict(list);known=collections.defaultdict(list);allocc=collections.defaultdict(list)
for pin in pins:
 p=package/'inputs'/pin['relative_path'];data=p.read_bytes();assert len(data)==pin['bytes'] and hashlib.sha256(data).hexdigest()==pin['sha256']
 g=json.loads(data)[1]['graphJSON'][1];a=g['sortedNodeAddresses'];auth={e['dstIndex'] for e in g['edges'] if e['address'][2]=='AUTHORS'}
 for n in g['nodes']:
  i=n['index'];key=json.dumps(a[i],separators=(',',':'))
  if a[i][2] not in {'COMMIT','ISSUE','PULL','REVIEW','COMMENT'}:continue
  allocc[key].append(p.name)
  (known if i in auth else missing)[key].append(p.name)
dup={k:v for k,v in missing.items() if len(v)>1};overlap={k:known[k] for k in missing if k in known};anydup={k:allocc[k] for k in missing if len(allocc[k])>1}
assert len(missing)==3037 and not dup and not overlap and not anydup
r={'status':'passed','graphs':len(pins),'missing_native_objects':len(missing),'missing_occurrences':sum(map(len,missing.values())),'repeated_missing_native_objects':dup,'missing_also_known_other_graph':overlap,'missing_with_any_crossgraph_occurrence':anydup,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':'Fixed completion domain: known authors fixed, per-object author chosen from its graph population or external. No cross-object real-person/history constraint. Distinct missing native addresses permit product of per-project completions; account overlap does not equate object authors.'}
(out/'RECEIPT.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
