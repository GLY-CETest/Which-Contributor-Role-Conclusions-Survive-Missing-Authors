#!/usr/bin/env python3
"""Recompute the new comparison bound directly from 100 pinned raw graphs."""
from pathlib import Path
from collections import Counter
import hashlib, json, time
from typed_supply_candidate import ROOT, OUT, PredicateGraph, envelopes, bound, term

RAW=OUT.parent/'raw_graphs'
def main():
    manifest=json.loads((ROOT/'ebce_www_20261010/coherent_completions/INPUT_HASHES.json').read_text())
    pins=[r for r in manifest['input_files'] if r['relative_path'].startswith('graphs/')]
    archived=json.loads((OUT/'TYPED_SUPPLY_CANDIDATE.json').read_text())
    expected={m:{r['index']:r for r in archived['models'][m]['rows']} for m in 'RTP'}
    witnesses={}
    for m in 'RTP':
        p=ROOT/('ebce_next_20261010/analysis/top10_order_witnesses.json' if m=='R' else f'ebce_next_20261010/ranking_sensitivity/{m}/top10_order_witnesses.json')
        case=next(r for r in json.loads(p.read_text()) if r['A']==2 and r['B']==16)
        witnesses[m]={r['index']:r for r in case['witnesses']}
    results={m:[] for m in 'RTP'}; receipts=[];start=time.time()
    for pin in pins:
        path=RAW/Path(pin['relative_path']).name;data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
        assert len(data)==pin['bytes'] and digest==pin['sha256'],path.name
        index=int(path.name.split('__')[0]);g=PredicateGraph(json.loads(data)[1]['graphJSON'][1])
        kinds=Counter(g.kind[o] for o in g.missing)
        for model in 'RTP':
            ev=g.evaluate if model=='R' else lambda a:g.evaluate_model(model,a)
            lo,hi=envelopes(g) if model=='R' else g.envelopes(model)
            base=ev({o:-1 for o in g.missing})
            a=sum(s=={'reporter'} for s in base.values());b=sum(s=={'commenter'} for s in base.values())
            f=sum(lo[u]==hi[u]=={'reporter'} for u in base)
            p=sum(lo[u]<={'commenter'}<=hi[u] for u in base)
            c=kinds['COMMENT'];k=sum(kinds[t] for t in ('COMMIT','PULL','REVIEW'))
            row={'index':index,'project':expected[model][index]['project'],'source_sha256':digest,'REP0':a,'COM0':b,'REP_removable_capacity':a-f,'new_COM_capacity':p-b,'missing_ISSUE':kinds['ISSUE'],'missing_COMMENT':c,'missing_coding':k,'old_upper':b-a+min(a-f+p-b,len(g.missing)),'issue_excluded_upper':b-a+min(a-f+p-b,k+c),'typed_supply_upper':bound(base,lo,hi,kinds)}
            assert row==expected[model][index],(model,index,row,expected[model][index])
            witness=witnesses[model][index]
            assignment={int(o):u for o,u in witness['assignments'].items()}
            completed=ev(assignment)
            assert sum(s=={'reporter'} for s in completed.values())==witness['A']
            assert sum(s=={'commenter'} for s in completed.values())==witness['B']
            assert sum(term(s) for s in completed.values())<=row['typed_supply_upper']
            row['existing_full_witness_margin_COM_minus_REP']=witness['B']-witness['A']
            results[model].append(row)
        receipts.append({'file':path.name,'bytes':len(data),'sha256':digest})
        if len(receipts)%10==0:print('RECOMPUTED',len(receipts),flush=True)
    assert len(receipts)==100
    out={'scope':'New REP>COM typed-supply bound directly regenerated from fixed raw graphs; unchanged completion domain and role predicates','graphs':100,'graph_bytes':sum(r['bytes'] for r in receipts),'source_commit':manifest['commit'],'source_hashes_verified':True,'matches_archived_feature_candidate':True,'existing_complete_witnesses_replayed':300,'new_bound_claimed_sharp':False,'model_summary':{m:{'REP0':sum(r['REP0'] for r in rows),'COM0':sum(r['COM0'] for r in rows),'old_COM_minus_REP_upper':sum(r['old_upper'] for r in rows),'issue_excluded_COM_minus_REP_upper':sum(r['issue_excluded_upper'] for r in rows),'typed_COM_minus_REP_upper':sum(r['typed_supply_upper'] for r in rows),'certified_REP_minus_COM_lower':-sum(r['typed_supply_upper'] for r in rows),'existing_full_witness_COM_minus_REP':sum(r['existing_full_witness_margin_COM_minus_REP'] for r in rows)} for m,rows in results.items()},'rows':results,'source_files':receipts,'seconds':time.time()-start}
    (OUT/'TYPED_SUPPLY_RAW_REPLAY.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k not in ('rows','source_files')},indent=2))

if __name__=='__main__':main()
