#!/usr/bin/env python3
"""New typed-supply upper bound; reuses archived typed features, never claims raw replay."""
from pathlib import Path
from collections import Counter
import hashlib, itertools, json, random, sys, time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent/'ebce/EBCE_WWW_V5_5_1_Graph_Research_20261010'
CORE = OUT/'prior_core/Query_Preservation_Public_Graphs_V5_2'
sys.path.insert(0, str(ROOT/'ebce_next_20261010/independent'))
sys.path.insert(0, str(ROOT/'ebce_next_20261010/ranking_sensitivity/independent'))
from verify_noncoding_endpoints import IndependentGraph, fixture, OWN
from verify_order_bounds import envelopes
from verify_predicate_ranking import PredicateGraph

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def term(roles): return int(roles == {'commenter'}) - int(roles == {'reporter'})

def bound(base, lo, hi, kinds):
    a = sum(v == {'reporter'} for v in base.values())
    b = sum(v == {'commenter'} for v in base.values())
    forced = sum(lo[u] == hi[u] == {'reporter'} for u in base)
    possible = sum(lo[u] <= {'commenter'} <= hi[u] for u in base)
    comments = kinds['COMMENT']
    coding = sum(kinds[t] for t in ('COMMIT','PULL','REVIEW'))
    rep_capacity = a - forced
    new_com_capacity = possible - b
    assert rep_capacity >= 0 and new_com_capacity >= 0
    gain = min(coding + comments, rep_capacity + min(comments,new_com_capacity))
    return b-a+gain

def new_fixture(seed):
    rng=random.Random(seed)
    kinds=['USER','USER','BOT','ISSUE','PULL','REVIEW','COMMIT','COMMENT']
    kinds += rng.choices(['ISSUE','PULL','REVIEW','COMMIT','COMMENT'],k=4)
    addr=[['s','x','USERLIKE',k] if k in {'USER','BOT'} else ['s','x',k] for k in kinds]
    edges=[]
    def add(a,b,k):edges.append({'srcIndex':a,'dstIndex':b,'address':['s','x',k]})
    for o in range(3,8):
        add(rng.randrange(3),o,'AUTHORS')
        if rng.random()<.2:add(rng.randrange(3),o,'AUTHORS')
    parents=[i for i,k in enumerate(kinds) if k in OWN]
    pulls=[i for i,k in enumerate(kinds) if k=='PULL']
    for o,k in enumerate(kinds):
        if k=='COMMENT':
            for p in rng.sample(parents,rng.randint(0,min(2,len(parents)))):add(o,p,'HAS_PARENT')
        if k=='COMMIT' and rng.random()<.5:add(rng.choice(pulls),o,'MERGED_AS')
        if k in set(OWN)|{'COMMENT'}:
            for u in range(3):
                if rng.random()<.35:add(u,o,'REACTS')
    return {'sortedNodeAddresses':addr,'nodes':[{'index':i} for i in range(len(kinds))],'edges':edges}

def check_fixture(raw, model):
    g=IndependentGraph(raw) if model=='R' else PredicateGraph(raw)
    pop=g.users if model=='R' else g.population
    ev=g.evaluate if model=='R' else lambda a:g.evaluate_model(model,a)
    lo,hi=envelopes(g) if model=='R' else g.envelopes(model)
    anchor={o:-1 for o in g.missing};base=ev(anchor)
    upper=bound(base,lo,hi,Counter(g.kind[o] for o in g.missing));count=0
    for targets in itertools.product([-1]+pop,repeat=len(g.missing)):
        assignment=dict(zip(g.missing,targets));roles=ev(assignment)
        for u in pop:
            assert lo[u]<=roles[u]<=hi[u]
            assert 'reporter' not in base[u] or 'reporter' in roles[u]
            delta=term(roles[u])-term(base[u]);assert delta<=1
            if delta>0:assert any(v==u and g.kind[o]!='ISSUE' for o,v in assignment.items())
            if roles[u]=={'commenter'} and base[u]!={'commenter'}:
                assert any(v==u and g.kind[o]=='COMMENT' for o,v in assignment.items())
        assert sum(term(v) for v in roles.values())<=upper
        count+=1
    return count

def tables():
    path=CORE/'structure_budget_analysis/PROJECT_FEATURES.json'
    features=json.loads(path.read_text())
    pins=json.loads((ROOT/'ebce_www_20261010/coherent_completions/INPUT_HASHES.json').read_text())
    pins={int(Path(r['relative_path']).name.split('__')[0]):r for r in pins['input_files'] if r['relative_path'].startswith('graphs/')}
    results={}
    for model in 'RTP':
        rows=[]
        for r in features:
            if r['model']!=model:continue
            assert r['graph_sha256']==pins[r['index']]['sha256']
            assert sum(r['missing_types'].values())==r['missing_objects']
            hist=r['anchor_role_mask_histogram'];a=hist.get('reporter',0);b=hist.get('commenter',0)
            forced=possible=0
            for key,n in r['floor_ceiling_mask_histogram'].items():
                low,high=map(int,key.split(':'))
                forced+=n if low==high==2 else 0
                possible+=n if (low&~16)==0 and (16&~high)==0 else 0
            rep_capacity=a-forced;new_com_capacity=possible-b
            comments=r['missing_types'].get('COMMENT',0)
            coding=sum(r['missing_types'].get(t,0) for t in ('COMMIT','PULL','REVIEW'))
            old=b-a+min(rep_capacity+new_com_capacity,r['missing_objects'])
            issue_excluded=b-a+min(rep_capacity+new_com_capacity,coding+comments)
            new=b-a+min(coding+comments,rep_capacity+min(comments,new_com_capacity))
            rows.append({'index':r['index'],'project':r['repo'],'source_sha256':r['graph_sha256'],'REP0':a,'COM0':b,'REP_removable_capacity':rep_capacity,'new_COM_capacity':new_com_capacity,'missing_ISSUE':r['missing_types'].get('ISSUE',0),'missing_COMMENT':comments,'missing_coding':coding,'old_upper':old,'issue_excluded_upper':issue_excluded,'typed_supply_upper':new})
        assert len(rows)==100
        prior=ROOT/('ebce_next_20261010/analysis/top10_order_results.json' if model=='R' else f'ebce_next_20261010/ranking_sensitivity/{model}/top10_order_results.json')
        old_record=next(x for x in json.loads(prior.read_text()) if x['A']==2 and x['B']==16)
        assert sum(x['old_upper'] for x in rows)==old_record['upper_B_minus_A']
        assert sum(x['REP0'] for x in rows)==old_record['A0']
        assert sum(x['COM0'] for x in rows)==old_record['B0']
        results[model]={'source':'ARCHIVED_INTERMEDIATE_FEATURES_NOT_RAW_REGENERATED','projects':100,'old_upper':sum(x['old_upper'] for x in rows),'issue_excluded_upper':sum(x['issue_excluded_upper'] for x in rows),'typed_supply_upper':sum(x['typed_supply_upper'] for x in rows),'rows':rows}
    return {'feature_file_sha256':sha(path),'models':results}

def main():
    start=time.time();out=tables();checks={}
    for model in 'RTP':
        old_count=sum(check_fixture(fixture(seed),model) for seed in range(1000))
        stress_count=sum(check_fixture(new_fixture(seed),model) for seed in range(500))
        checks[model]={'archived_fixtures':1000,'archived_assignments':old_count,'new_stress_fixtures':500,'new_stress_assignments':stress_count,'all_properties_and_bound_pass':True}
    out['synthetic_validation']=checks
    out['raw_graph_replay']='NOT_RUN_MISSING_RAW_GRAPHS'
    out['independent_proof_review']='PENDING'
    out['seconds']=time.time()-start
    (OUT/'TYPED_SUPPLY_CANDIDATE.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'models':{m:{k:v for k,v in d.items() if k!='rows'} for m,d in out['models'].items()},'synthetic_validation':checks,'raw_graph_replay':out['raw_graph_replay'],'seconds':out['seconds']},indent=2))
if __name__=='__main__':main()
