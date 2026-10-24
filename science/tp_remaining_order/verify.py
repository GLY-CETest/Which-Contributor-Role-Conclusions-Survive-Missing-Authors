#!/usr/bin/env python3
"""Portable independent verifier for the fixed T/P (5,63) resource certificate.
Standard library only. No producer import, old reports, optimizer, or corpus
world enumeration. Independently parse all pinned graphs and rederive all
200 rows, 12,600 bounds, and every literal DEV-MER singleton.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import argparse
import hashlib
import json

EXT = '<EXTERNAL>'
DEV, REP, MER, REV, COM, CHE = (1 << i for i in range(6))
DM, ALL = DEV | MER, 63
CLASSES = ('DEV', 'REP', 'MER', 'REVIEW', 'ISSUE_COMMENT', 'PULL_COMMENT')
QUAL = {'ISSUE', 'PULL', 'REVIEW'}
REACT = QUAL | {'COMMENT'}
DIRECT = {'ISSUE': REP, 'PULL': DEV, 'REVIEW': REV}

@dataclass
class Graph:
    users: tuple
    objects: dict  # id -> (type, known author or None, merged)
    parents: dict
    reactions: tuple
    def missing(self):
        return tuple(sorted(o for o, (_, a, _) in self.objects.items() if a is None))

def score(q):
    return int(q == ALL) - int(q == DM)

def literal(model, g, assignment):
    """Full complete-world evaluator; known BOT authors remain in authors."""
    assert set(assignment) <= set(g.missing())
    assert set(assignment.values()) <= set(g.users) | {EXT}
    authors = {o: assignment.get(o, EXT) if a is None else a
               for o, (_, a, _) in g.objects.items()}
    profiles = dict.fromkeys(g.users, 0)
    for o, (kind, _, merged) in g.objects.items():
        u = authors[o]
        if u not in profiles:
            continue
        role = DIRECT.get(kind, 0)
        if kind == 'COMMIT':
            role = MER if merged else DEV
        elif kind == 'COMMENT':
            p = g.parents.get(o)
            if p in g.objects and g.objects[p][0] in QUAL:
                typ = g.objects[p][0]
                if authors[p] == u:
                    role = DIRECT[typ]
                elif authors[p] is not None:
                    role = COM if typ == 'ISSUE' else (REV if model == 'P' and typ == 'PULL' else 0)
        profiles[u] |= role
    for u, o in g.reactions:
        if u in profiles and o in g.objects and g.objects[o][0] in REACT:
            if authors[o] is not None and authors[o] != u:
                profiles[u] |= CHE
    return profiles

PIN_SHA='795d686373c1fe5738ad6261542d71722234ee122ecd493192dddd85ee45135b'
TYPES={'ISSUE','PULL','COMMIT','REVIEW','COMMENT'}

def sha(blob):return hashlib.sha256(blob).hexdigest()
def read_checked(path, pin):
    b=path.read_bytes()
    assert len(b)==pin['bytes'] and sha(b)==pin['sha256'], ('INPUT_PIN_MISMATCH',str(path))
    return b

def parse(path,pin):
    raw=json.loads(read_checked(path,pin))[1]['graphJSON'][1]
    addresses=raw['sortedNodeAddresses']
    present={node['index'] for node in raw['nodes']}
    actors={i for i in present if addresses[i][:3]==['sourcecred','github','USERLIKE'] and addresses[i][3] in {'USER','BOT'}}
    users=tuple(sorted(i for i in actors if addresses[i][3]=='USER'))
    bots=actors-set(users)
    objects={i:[addresses[i][2],None,False] for i in present if addresses[i][:2]==['sourcecred','github'] and addresses[i][2] in TYPES}
    rawauthors=defaultdict(set); parents=defaultdict(set); reactions=set()
    for edge in raw['edges']:
        src,dst,kind=edge['srcIndex'],edge['dstIndex'],edge['address'][2]
        if kind=='AUTHORS' and dst in objects:rawauthors[dst].add(src)
        if src not in present or dst not in present:continue
        if kind=='HAS_PARENT' and src in objects and dst in objects and objects[src][0]=='COMMENT' and objects[dst][0] in QUAL:
            parents[src].add(dst)
        elif kind=='MERGED_AS' and src in objects and dst in objects and objects[src][0]=='PULL' and objects[dst][0]=='COMMIT':
            objects[dst][2]=True
        elif kind=='REACTS' and src in users and dst in objects and objects[dst][0] in REACT:
            reactions.add((src,dst))
    for obj,authors in rawauthors.items():
        assert len(authors)==1 and authors<=actors, ('UNSUPPORTED_AUTHOR_DOMAIN',str(path),obj,authors)
        objects[obj][1]=next(iter(authors))
    assert all(len(ps)==1 for ps in parents.values()),('MULTIPLE_PARENTS',str(path))
    parent={c:next(iter(ps)) for c,ps in parents.items()}
    assert all(o in parent for o,(typ,a,_) in objects.items() if typ=='COMMENT' and a is None),('MISSING_COMMENT_PARENT',str(path))
    g=Graph(users,{o:tuple(rec) for o,rec in objects.items()},parent,tuple(sorted(reactions)))
    g.bot_indices=tuple(sorted(bots))
    denom={'counted_USER':len(users),'excluded_BOT_retained_author':len(bots),
           'present_REPO':sum(addresses[i][:3]==['sourcecred','github','REPO'] for i in present),
           'eligible_objects':len(objects),'eligible_by_type':dict(sorted(Counter(r[0] for r in objects.values()).items())),
           'missing_objects':len(g.missing()),'missing_by_type':dict(sorted(Counter(objects[o][0] for o in g.missing()).items()))}
    return g,denom

def analyze(model,g,denom):
    anchor=literal(model,g,{})
    histogram=[0]*64
    for mask in anchor.values():histogram[mask]+=1
    resources={name:set() for name in CLASSES}
    for obj in g.missing():
        typ,_,merged=g.objects[obj]
        if typ=='COMMIT':resources['MER' if merged else 'DEV'].add(obj)
        elif typ=='PULL':resources['DEV'].add(obj)
        elif typ=='ISSUE':resources['REP'].add(obj)
        elif typ=='REVIEW':resources['REVIEW'].add(obj)
        elif typ=='COMMENT':
            p=g.parents.get(obj)
            if p is not None and g.objects[p][0] in ('ISSUE','PULL'):
                resources[g.objects[p][0]+'_COMMENT'].add(obj)
    assert sum(map(len,resources.values()))==len(set().union(*resources.values()))
    departures={}; entrants={}
    for u,mask in anchor.items():
        # Known BOT author is never equal to a counted USER; missing None is other
        # at the completed external anchor, but not-known-own is only necessary.
        issue_comments={c for c in resources['ISSUE_COMMENT'] if g.objects[g.parents[c]][1]!=u}
        pull_comments={c for c in resources['PULL_COMMENT'] if g.objects[g.parents[c]][1]!=u}
        if mask==DM:
            possible=resources['REP']|resources['REVIEW']|issue_comments
            if model=='P':possible=possible|pull_comments
            if possible:departures[u]=possible
        elif mask & CHE and mask!=ALL:
            pools={DEV:resources['DEV'],REP:resources['REP'],MER:resources['MER'],
                   REV:resources['REVIEW'] | (pull_comments if model=='P' else set()),COM:issue_comments}
            absent={role:set(pool) for role,pool in pools.items() if not mask & role}
            assert absent
            if all(absent.values()):entrants[u]=absent
    candidates=set(departures)|set(entrants)
    tables=[]
    for bits in range(1,64):
        selected=[name for j,name in enumerate(CLASSES) if bits & (1<<j)]
        pool=set().union(*(resources[name] for name in selected))
        charged_dep={u for u,choices in departures.items() if choices<=pool}
        charged_ent={u for u,required in entrants.items() if any(choices<=pool for choices in required.values())}
        charged=charged_dep|charged_ent
        free=candidates-charged
        tables.append({'subset_mask':bits,'classes':selected,'resource_objects':sorted(pool),
                       'charged_departures':sorted(charged_dep),'charged_entrants':sorted(charged_ent),
                       'free_accounts':sorted(free),'charged_count':len(charged),'free_count':len(free),
                       'capacity':len(pool),'gain_upper_bound':len(free)+min(len(charged),len(pool))})
    selected=min(tables,key=lambda r:(r['gain_upper_bound'],r['subset_mask']))
    anchorF=histogram[ALL]-histogram[DM]
    return {'model':model,'denominators':denom,'anchor_histogram':histogram,
            'anchor_profiles':{str(u):mask for u,mask in sorted(anchor.items())},
            'anchor_F':anchorF,'resources':{k:sorted(v) for k,v in resources.items()},
            'departure_choices':{str(u):sorted(s) for u,s in sorted(departures.items())},
            'entrant_required_pools':{str(u):{str(r):sorted(s) for r,s in sorted(pools.items())} for u,pools in sorted(entrants.items())},
            'candidate_counts':{'departures':len(departures),'entrants':len(entrants),'total':len(candidates)},
            'all_63_bounds':tables,'selected_subset_mask':selected['subset_mask'],
            'gain_upper_bound':selected['gain_upper_bound'],'F_upper_bound':anchorF+selected['gain_upper_bound']}

ROLE={'DEV':DEV,'REP':REP,'MER':MER,'REV':REV,'COM':COM,'CHE':CHE}

def local_singleton(model,g,u,received,known_actions,targets):
    def author(o):
        if o==received:return u
        return EXT if g.objects[o][1] is None else g.objects[o][1]
    q=0
    for o in known_actions[u]+[received]:
        typ,_,merged=g.objects[o]
        if typ=='COMMIT':q|=MER if merged else DEV
        elif typ in DIRECT:q|=DIRECT[typ]
        elif typ=='COMMENT':
            p=g.parents.get(o)
            if p in g.objects and g.objects[p][0] in QUAL:
                ptyp=g.objects[p][0]
                if author(p)==u:q|=DIRECT[ptyp]
                elif author(p) is not None:
                    if ptyp=='ISSUE':q|=COM
                    elif model=='P' and ptyp=='PULL':q|=REV
    if any(author(t)!=u for t in targets[u]):q|=CHE
    return q

def literal_singletons(model,g,row):
    owned=defaultdict(list);targets=defaultdict(list)
    for o,(_,a,_) in g.objects.items():
        if a is not None:owned[a].append(o)
    for u,o in g.reactions:targets[u].append(o)
    trials=0;positive=0
    for us,mask in row['anchor_profiles'].items():
        if mask!=DM:continue
        u=int(us);exact=set()
        for o in g.missing():
            q=local_singleton(model,g,u,o,owned,targets)
            trials+=1
            if score(q)>score(mask):exact.add(o)
        assert exact==set(row['departure_choices'].get(us,[])),('LITERAL_SINGLETON_MISMATCH',model,u)
        positive+=len(exact)
    return trials,positive

def eq(a,b,label):
    assert a==b,('CERTIFICATE_MISMATCH',label)

def bind_row(g,e,c,pin):
    eq(set(c), {'model','input_path','input_sha256','input_bytes','denominator','counted_user_indices','excluded_bot_indices','missing_object_indices','anchor_profiles','anchor_histogram','anchor_DEV_MER','anchor_all6','anchor_F','resource_classes','missing_objects_outside_six_classes','departures','all6_necessary_candidates','necessary_or_pool_catalog','all_63_bounds','selected_bound_index','selected_certificate','selected_gain_upper','full_domain_F_upper'}, 'row schema keys')
    for item in c['departures']:eq(set(item), {'account','positive_singleton_objects'}, 'departure schema keys')
    eq(c['input_sha256'],pin['sha256'],'input hash');eq(c['input_bytes'],pin['bytes'],'input bytes')
    eq(c['model'],e['model'],'model')
    eq(c['denominator'],{'counted_USER_accounts':len(g.users),'excluded_known_BOT_accounts':len(g.bot_indices),'missing_author_objects':len(g.missing())},'denominator')
    eq(c['counted_user_indices'],list(g.users),'counted USER set');eq(c['excluded_bot_indices'],list(g.bot_indices),'excluded BOT set')
    eq(c['missing_object_indices'],list(g.missing()),'all missing objects')
    eq(c['anchor_profiles'],[[int(u),q] for u,q in sorted(e['anchor_profiles'].items(),key=lambda it:int(it[0]))],'all anchor profiles')
    eq(c['anchor_histogram'],{str(i):n for i,n in enumerate(e['anchor_histogram']) if n},'anchor histogram')
    eq(c['anchor_DEV_MER'],e['anchor_histogram'][DM],'anchor DEV-MER');eq(c['anchor_all6'],e['anchor_histogram'][ALL],'anchor all6');eq(c['anchor_F'],e['anchor_F'],'anchor F')
    eq(c['resource_classes'],e['resources'],'six actual resource classes')
    union=set().union(*(set(x) for x in e['resources'].values()))
    eq(c['missing_objects_outside_six_classes'],sorted(set(g.missing())-union),'outside selected family')
    actual_dep={str(x['account']):x['positive_singleton_objects'] for x in c['departures']}
    eq(len(actual_dep),len(c['departures']),'duplicate departure account')
    eq(actual_dep,{u:e['departure_choices'].get(u,[]) for u,q in e['anchor_profiles'].items() if q==DM},'all departure singleton sets including impossible empty sets')
    catalog=c['necessary_or_pool_catalog'];used=set();actual_ent={}
    for candidate in c['all6_necessary_candidates']:
        eq(set(candidate), {'account','anchor_mask','required_or_pool_ids'}, 'entrant schema keys')
        u=str(candidate['account']);eq(candidate['anchor_mask'],e['anchor_profiles'][u],'entrant anchor profile')
        assert u not in actual_ent
        actual_ent[u]={str(ROLE[role]):catalog[pid] for role,pid in candidate['required_or_pool_ids'].items()}
        used.update(candidate['required_or_pool_ids'].values())
    eq(used,set(catalog),'unused or missing catalog pool')
    eq(actual_ent,e['entrant_required_pools'],'complete entrant necessary OR-pools')
    truth={tuple(sorted(b['classes'])):b for b in e['all_63_bounds']}
    seen=set()
    for b in c['all_63_bounds']:
        key=tuple(sorted(b['types']));assert key in truth and key not in seen;seen.add(key);t=truth[key]
        eq(b,{'types':list(key),'supply':t['capacity'],'charged':t['charged_count'],'free':t['free_count'],'positive_gain_upper':t['gain_upper_bound']},'63-union bound '+str(key))
    eq(len(seen),63,'number of resource unions')
    selected=c['all_63_bounds'][c['selected_bound_index']];t=truth[tuple(sorted(selected['types']))]
    eq(selected['positive_gain_upper'],e['gain_upper_bound'],'selected minimum')
    eq(c['selected_certificate'],{'resource_objects':t['resource_objects'],'charged_accounts':sorted(t['charged_departures']+t['charged_entrants']),'free_accounts':t['free_accounts']},'selected capacity/charged/free actual sets')
    eq(c['selected_gain_upper'],e['gain_upper_bound'],'selected gain upper')
    eq(c['full_domain_F_upper'],e['F_upper_bound'],'full-domain F upper')
    return t

def main():
    if not __debug__:
        raise SystemExit('Run verifier without -O: assertions are mandatory checks')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package-root',required=True,type=Path)
    ap.add_argument('--cert-dir',required=True,type=Path)
    ap.add_argument('--out',required=True,type=Path)
    args=ap.parse_args()
    root=args.package_root.resolve(strict=True)
    certdir=args.cert_dir.resolve(strict=True)
    out=args.out.resolve()
    if out.exists() or args.out.is_symlink():
        raise SystemExit('Refusing to overwrite existing output path')
    if out.is_relative_to(root) or out.is_relative_to(certdir):
        raise SystemExit('Output must be outside both input package and certificate directory')
    pinfile=root/'EXPECTED_SCIENTIFIC_INPUTS.json'
    assert pinfile.resolve(strict=True).is_relative_to(root), 'UNSAFE_MANIFEST_PATH'
    pb=pinfile.read_bytes();assert sha(pb)==PIN_SHA, 'MANIFEST_IDENTITY_MISMATCH'
    pins=json.loads(pb)['files'];assert len(pins)==103
    for rel in pins:
        assert not Path(rel).is_absolute() and (root/rel).resolve().is_relative_to(root), 'UNSAFE_INPUT_PATH'
    before={rel:sha(read_checked(root/rel,p)) for rel,p in pins.items()}
    certbytes=(certdir/'CERTIFICATE.json').read_bytes()
    cert=json.loads(certbytes)
    summarybytes=(certdir/'SUMMARY.json').read_bytes()
    summary=json.loads(summarybytes)
    required_keys={'schema_version','analysis_id','target','input_manifest_sha256','input_count','model_graph_rows','subset_bound_count','resource_classes','models','rows'}
    eq(set(cert),required_keys,'certificate schema keys')
    eq(cert['schema_version'],1,'schema version')
    eq(cert['analysis_id'],'tp_remaining_order_5_63_six_resource_v1','analysis identity')
    eq(cert['target'],{'A':5,'B':63,'objective':'H_all6-H_DEV_MER'},'target')
    eq(cert['input_manifest_sha256'],PIN_SHA,'input manifest identity')
    eq(cert['input_count'],103,'input count')
    eq(cert['model_graph_rows'],200,'model graph count')
    eq(cert['subset_bound_count'],12600,'subset count')
    eq(cert['resource_classes'],list(CLASSES),'six resource family')
    eq(summary,{**{k:v for k,v in cert.items() if k!='rows'},'certificate_sha256':sha(certbytes)},'summary binding')
    rows={(r['input_path'],r['model']):r for r in cert['rows']}
    eq(len(rows),len(cert['rows']),'duplicate graph-model row')
    graphpins={r:p for r,p in pins.items() if r.startswith('science/inputs/graphs/')}
    eq(len(graphpins),100,'pinned graph count')
    eq(set(rows),{(r,m) for r in graphpins for m in ('T','P')},'complete 2x100 row coverage')
    totals={m:Counter() for m in ('T','P')}
    singleton=Counter()
    for i,(rel,pin) in enumerate(sorted(graphpins.items()),1):
        g,den=parse(root/rel,pin)
        for model in ('T','P'):
            expected=analyze(model,g,den)
            chosen=bind_row(g,expected,rows[rel,model],pin)
            trials,edges=literal_singletons(model,g,expected)
            singleton[model+'_literal_trials']+=trials
            singleton[model+'_positive_singletons']+=edges
            totals[model].update({'graphs':1,'counted_USER_accounts':len(g.users),
                'excluded_BOT_accounts':len(g.bot_indices),'missing_author_objects':len(g.missing()),
                'anchor_DEV_MER':expected['anchor_histogram'][DM],'anchor_all6':expected['anchor_histogram'][ALL],
                'anchor_F':expected['anchor_F'],'departure_candidates':len(expected['departure_choices']),
                'departure_singleton_alternatives':edges,'all6_necessary_candidates':len(expected['entrant_required_pools']),
                'selected_free_allowance':chosen['free_count'],
                'selected_effective_charged_allowance':min(chosen['charged_count'],chosen['capacity']),
                'positive_gain_upper':expected['gain_upper_bound'],'full_domain_F_upper':expected['F_upper_bound'],
                'bounds_evaluated':63})
        if i%10==0:print('Verified graphs:',i,flush=True)
    eq(set(cert['models']),{'T','P'},'model coverage')
    statuses={}
    for model,total in totals.items():
        eq(set(cert['models'][model]), set(total)|{'status','sharpness_claimed','minimum_budget_claimed','family_expansion_permitted'}, 'model summary keys')
        for key,value in total.items():eq(cert['models'][model][key],value,'model total '+model+' '+key)
        for field in ['sharpness_claimed','minimum_budget_claimed','family_expansion_permitted']:
            eq(cert['models'][model][field],False,field)
        expected_status='STRICT_ORDER_BOUND_PENDING_AUDIT' if total['full_domain_F_upper']<0 else 'UNKNOWN'
        eq(cert['models'][model]['status'],expected_status,'producer status '+model)
        statuses[model]='CERTIFIED_STRICT_NONREVERSAL' if total['full_domain_F_upper']<0 else 'UNKNOWN_FIXED_FAMILY_STOP'
    after={rel:sha(read_checked(root/rel,p)) for rel,p in pins.items()}
    eq(before,after,'all 103 input hashes unchanged')
    eq(sha(pinfile.read_bytes()),PIN_SHA,'manifest unchanged')
    eq((certdir/'CERTIFICATE.json').read_bytes(),certbytes,'certificate unchanged during verification')
    eq((certdir/'SUMMARY.json').read_bytes(),summarybytes,'summary unchanged during verification')
    result={'decision':'PASS','analysis_id':cert['analysis_id'],'model_status':statuses,
        'totals':{m:dict(t) for m,t in totals.items()},'literal_singleton_checks':dict(singleton),
        'raw_graphs':100,'model_graph_rows':200,'subset_bounds_bound':12600,
        'input_files_checked':103,'input_hashes_before_after_equal':True,
        'input_manifest_sha256':PIN_SHA,'certificate_sha256':sha(certbytes),
        'summary_sha256':sha(summarybytes),
        'verifier_sha256':sha(Path(__file__).read_bytes()),
        'all_candidate_sets_and_required_OR_pools_bound':True,
        'selected_resource_charged_free_lists_bound':True,
        'exact_endpoint_claimed':False,'minimum_budget_claimed':False,
        'no_corpus_world_enumeration':True,'no_producer_import':True,'no_old_numerical_oracle':True,
        'promotion_performed':False}
    out.mkdir(parents=True,exist_ok=False)
    (out/'VERIFICATION.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=='__main__':main()
