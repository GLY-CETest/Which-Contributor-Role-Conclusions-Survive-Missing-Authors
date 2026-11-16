"""Gate A data-only canonical masks. No role evaluation, bounds, solver or IO.

The original byte source is never changed. Holdout authors are returned in a
separate object, not embedded in the manifest consumed by a future method.
"""
from collections import defaultdict
import hashlib,json,re
import preflight

TYPES=('COMMENT','COMMIT','ISSUE','PULL','REVIEW')
SEEDS=('EBCE-expansion-v1-1','EBCE-expansion-v1-2','EBCE-expansion-v1-3')
SCHEMES=('C-object','C-pair')

def require(ok,why):
    if not ok:raise ValueError(why)
def canonical(value):
    def valid(x):return isinstance(x,str) or isinstance(x,list) and all(valid(y) for y in x)
    require(isinstance(value,list) and valid(value),'Canonical identity requires arrays and strings only')
    return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
def _digest(data):return hashlib.sha256(data).digest()
def build_context(source_bytes,manifest):
    require(hashlib.sha256(source_bytes).hexdigest()==manifest['source_sha256'],'Source bytes drift')
    plain=preflight.decompress_bounded(source_bytes,8*1024**2,64*1024**2)
    graph,addresses,nodes,repos,owners,unmapped=preflight.parse_and_own(plain)
    repo_key=manifest['unit'].split('::',1)[1].casefold()
    require(repo_key in repos,'Absent repository')
    admission=manifest['eligibility']
    require(admission['unit']==manifest['unit'],'Admission unit drift')
    report,objects=preflight.check_slice(graph,addresses,nodes,owners,repo_key,manifest,admission,
        manifest['protocol_sha256'],{'path':manifest['source_file'],'sha256':manifest['source_sha256']},unmapped)
    authors={o:set() for o in objects};author_edges=defaultdict(list);parents=defaultdict(set)
    for index in manifest['role_edge_indices']:
        edge=graph['edges'][index];s,t,rel=edge['srcIndex'],edge['dstIndex'],edge['address'][2]
        if rel=='AUTHORS':authors[t].add(s);author_edges[t].append(index)
        elif rel=='HAS_PARENT' and addresses[s][2]=='COMMENT' and addresses[t][2] in ('ISSUE','PULL','REVIEW'):
            parents[s].add(t)
    require(all(len(ps)<=1 for ps in parents.values()),'Frozen C pair premise changed')
    return {'unit':manifest['unit'],'source_sha256':manifest['source_sha256'],
        'repo_address':addresses[repos[repo_key]],'addresses':addresses,'objects':tuple(sorted(objects)),
        'authors':authors,'author_edges':dict(author_edges),'parents':dict(parents),
        'U_R_indices':list(manifest['U_R_indices']),'U_TP_indices':list(manifest['U_TP_indices']),
        'original_exact_input_gate':admission['exact_input_gate'],'data_check':report['data_only_checks']}

def generate(context,commit,scheme,seed):
    require(re.fullmatch('[0-9a-f]{40}',commit) is not None,'Invalid frozen commit')
    require(scheme in SCHEMES and seed in SEEDS,'Unprespecified C scenario')
    address=context['addresses'];authors=context['authors'];objects=context['objects']
    singles={o for o in objects if len(authors[o])==1};natural=sorted(o for o in objects if not authors[o])
    repo=context['repo_address'];groups={};selected_pairs=[];masked=set()
    def ranked(candidates,is_pair=False):
        records=[]
        for ident in candidates:
            native=[address[ident[0]],address[ident[1]]] if is_pair else address[ident]
            digest=_digest(canonical([seed,commit,repo,native]))
            require(isinstance(digest,bytes) and len(digest)==32,'Invalid SHA256 digest')
            records.append((digest,canonical(native),ident))
        return sorted(records,key=lambda record:record[:2])
    if scheme=='C-object':
        for kind in TYPES:
            order=ranked([o for o in singles if address[o][2]==kind]);chosen=order[:len(order)//20]
            selected=[o for _,_,o in chosen];masked.update(selected)
            groups[kind]={'candidate_count':len(order),'selected_count':len(chosen),
                'selected_objects':selected,'selected_sha256':[digest.hex() for digest,_,_ in chosen]}
    else:
        pairs={(c,p) for c in singles if address[c][2]=='COMMENT' for p in context['parents'].get(c,()) if p in singles}
        order=ranked(pairs,True);chosen=order[:len(order)//20]
        selected_pairs=[list(pair) for _,_,pair in chosen]
        masked={o for pair in selected_pairs for o in pair}
        groups['PAIR']={'candidate_count':len(order),'selected_count':len(chosen),
            'selected_pairs':selected_pairs,'selected_sha256':[digest.hex() for digest,_,_ in chosen]}
    masked=sorted(masked);require(set(masked).isdisjoint(natural),'New mask overlaps natural missing')
    edges=sorted(e for o in masked for e in context['author_edges'][o])
    holdout=[]
    for o in masked:
        author=next(iter(authors[o]));kind=address[author][3]
        require(author in context['U_R_indices'],'Holdout author absent from fixed R U')
        require(kind in ('USER','BOT'),'Unknown holdout author type')
        require((author in context['U_TP_indices'])==(kind=='USER'),'Fixed TP holdout domain drift')
        holdout.append({'object_index':o,'author_index':author,'author_type':kind,
            'completion_representative':{'R':author,'T':author if kind=='USER' else -1,'P':author if kind=='USER' else -1}})
    mask={'schema':'ebce-C-mask-manifest-v1.2','unit':context['unit'],'source_sha256':context['source_sha256'],
        'commit':commit,'scheme':scheme,'seed':seed,'serialization':'canonical-json-array-v1.2',
        'original_exact_input_gate':context['original_exact_input_gate'],
        'U_R_indices':context['U_R_indices'],'U_TP_indices':context['U_TP_indices'],
        'natural_missing_indices':natural,'newly_masked_indices':masked,
        'combined_missing_indices':sorted(set(natural)|set(masked)),
        'masked_AUTHORS_edge_indices':edges,'selected_pairs':selected_pairs,'selection_groups':groups,
        'counts':{'natural_missing':len(natural),'newly_masked':len(masked),'combined_missing':len(natural)+len(masked),
            'new_by_type':{kind:sum(address[o][2]==kind for o in masked) for kind in TYPES},
            'selected_pairs':len(selected_pairs),'pair_endpoint_occurrences':2*len(selected_pairs),
            'pair_endpoint_duplicates_removed':2*len(selected_pairs)-len(masked) if scheme=='C-pair' else 0,
            'masked_AUTHORS_edges':len(edges)},
        'fixed_population_before_masking':True,'non_AUTHORS_edges_unchanged':True,
        'method_execution_enabled':False}
    return {'mask':mask,'private_holdout':{'schema':'ebce-C-private-holdout-v1.2','unit':context['unit'],
        'commit':commit,'scheme':scheme,'seed':seed,'not_method_input':True,'entries':holdout}}
