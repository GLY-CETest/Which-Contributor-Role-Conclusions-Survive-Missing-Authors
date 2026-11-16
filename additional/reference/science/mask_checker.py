"""Gate A independent raw-derived verifier. Does not import mask_generator.

RawSlice is used only for frozen source/ownership/U/edge reconstruction; neither
evaluate nor any scientific optimizer/oracle is called by this module.
"""
import hashlib,json,re,zlib
from collections import defaultdict
import independent_raw

def require(ok,why):
    if not ok:raise ValueError(why)
def _encode(x):
    def strings_or_lists(v):return isinstance(v,str) or type(v) is list and all(strings_or_lists(t) for t in v)
    require(type(x) is list and strings_or_lists(x),'Noncanonical address payload')
    return json.JSONEncoder(ensure_ascii=False,allow_nan=False,separators=(',',':')).encode(x).encode('utf-8')
def _digest(data):return hashlib.sha256(data).digest()
def verify(source_bytes,manifest,commit,scheme,seed,product):
    require(re.fullmatch('[0-9a-f]{40}',commit) is not None,'Bad commit identity')
    require(scheme in ('C-object','C-pair') and seed in ('EBCE-expansion-v1-1','EBCE-expansion-v1-2','EBCE-expansion-v1-3'),'Unprespecified scenario')
    require(len(source_bytes)<=8*1024**2,'Compressed input safety limit')
    inflater=zlib.decompressobj();plain=inflater.decompress(source_bytes,64*1024**2+1)
    require(len(plain)<=64*1024**2 and inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail,'Inflated/trailing input safety limit')
    raw=independent_raw.RawSlice(source_bytes,manifest)
    address=raw.address;admission=manifest['eligibility'];kinds=('COMMENT','COMMIT','ISSUE','PULL','REVIEW')
    require(all(len(v)<=1 for v in raw.parent.values()),'Multiple qualifying parents')
    repo_ids=[i for i in raw.kind if raw.kind[i]=='REPO'];require(len(repo_ids)==1,'Ambiguous native repository')
    repo=address[repo_ids[0]];single=[o for o in raw.objects if len(raw.authors[o])==1]
    natural=sorted(raw.missing);groups={};pairs=[];selected=set()
    def ordering(items,pair=False):
        scored=[]
        for item in items:
            ident=[address[item[0]],address[item[1]]] if pair else address[item]
            score=_digest(_encode([seed,commit,repo,ident]));require(len(score)==32,'Bad digest length')
            scored.append((score.hex(),_encode(ident),item))
        scored.sort(key=lambda record:(record[0],record[1]));return scored
    if scheme=='C-object':
        for kind in kinds:
            all_choices=ordering(o for o in single if raw.kind[o]==kind);taken=all_choices[:len(all_choices)//20]
            objects=[record[2] for record in taken];selected.update(objects)
            groups[kind]={'candidate_count':len(all_choices),'selected_count':len(taken),
                'selected_objects':objects,'selected_sha256':[record[0] for record in taken]}
    else:
        available=set(single);pair_set=set()
        for c in single:
            if raw.kind[c]=='COMMENT':
                for p in raw.parent[c]:
                    if p in available:pair_set.add((c,p))
        all_choices=ordering(pair_set,True);taken=all_choices[:len(all_choices)//20]
        pairs=[list(record[2]) for record in taken]
        for c,p in pairs:selected.update((c,p))
        groups['PAIR']={'candidate_count':len(all_choices),'selected_count':len(taken),
            'selected_pairs':pairs,'selected_sha256':[record[0] for record in taken]}
    selected=sorted(selected);selected_set=set(selected);require(not selected_set.intersection(natural),'Natural slot newly masked')
    # Re-scan every raw edge; do not trust generator's target-to-edge table.
    removed=[]
    for index,edge in enumerate(raw.raw['edges']):
        if edge['address'][2]=='AUTHORS' and edge['dstIndex'] in selected_set:
            require(index in manifest['role_edge_indices'] and edge['srcIndex'] in raw.accounts,'Invalid hidden author edge')
            removed.append(index)
    unchanged=[index for index,e in enumerate(raw.raw['edges']) if e['address'][2]!='AUTHORS']
    require(set(removed).isdisjoint(unchanged),'Non-AUTHORS changed')
    expected={'schema':'ebce-C-mask-manifest-v1.2','unit':manifest['unit'],'source_sha256':manifest['source_sha256'],
        'commit':commit,'scheme':scheme,'seed':seed,'serialization':'canonical-json-array-v1.2',
        'original_exact_input_gate':admission['exact_input_gate'],
        'U_R_indices':sorted(raw.accounts),'U_TP_indices':sorted(raw.humans),
        'natural_missing_indices':natural,'newly_masked_indices':selected,'combined_missing_indices':sorted(set(natural)|selected_set),
        'masked_AUTHORS_edge_indices':removed,'selected_pairs':pairs,'selection_groups':groups,
        'counts':{'natural_missing':len(natural),'newly_masked':len(selected),'combined_missing':len(natural)+len(selected),
            'new_by_type':{kind:sum(raw.kind[o]==kind for o in selected) for kind in kinds},
            'selected_pairs':len(pairs),'pair_endpoint_occurrences':2*len(pairs),
            'pair_endpoint_duplicates_removed':2*len(pairs)-len(selected) if scheme=='C-pair' else 0,'masked_AUTHORS_edges':len(removed)},
        'fixed_population_before_masking':True,'non_AUTHORS_edges_unchanged':True,'method_execution_enabled':False}
    require(product['mask']==expected,'Independent mask/selection/edge/domain mismatch')
    entries=[]
    for o in selected:
        account=tuple(raw.authors[o])[0];typ=address[account][3]
        require((account in raw.humans)==(typ=='USER'),'Holdout USER/BOT mapping mismatch')
        entries.append({'object_index':o,'author_index':account,'author_type':typ,
            'completion_representative':{'R':account,'T':account if account in raw.humans else -1,'P':account if account in raw.humans else -1}})
    expected_holdout={'schema':'ebce-C-private-holdout-v1.2','unit':manifest['unit'],'commit':commit,
        'scheme':scheme,'seed':seed,'not_method_input':True,'entries':entries}
    require(product['private_holdout']==expected_holdout,'Independent holdout mismatch')
    return {'status':'pass','unit':manifest['unit'],'scheme':scheme,'seed':seed,
        'counts':expected['counts'],'fixed_population_checked':True,'all_hidden_AUTHORS_representations_checked':True,
        'non_AUTHORS_zero_change':True,'raw_reconstruction_only_no_role_evaluation':True,'method_execution_enabled':False}
