"""Independent raw-derived family regeneration and complete-witness checking.

Does not import production compiler/adapter/evaluator. This module uses the
already independent RawSlice representation, sets of role names, and a local
edge predicate different from the compiler's explicit productive/neutral rules.
No empirical reads or solver calls occur at import.
"""

QUERY='REP_only_gt_COM_only'
BITS={'DEV':1,'REP':2,'MER':4,'REV':8,'COM':16,'CHE':32}


def require(ok, detail):
    if not ok: raise ValueError(detail)


def local_predicate(raw, model):
    """Build a recipient-local raw predicate; all unreceived missing slots external."""
    pop = set(raw.population(model)); missing = set(raw.missing)
    require(all(len(a)<=1 for a in raw.authors.values()), 'Raw bundle premise: multiple known authors')
    require(all(len(p)<=1 for p in raw.parent.values()), 'Raw bundle premise: multiple qualifying parents')
    fixed_direct = {u:set() for u in pop}
    fixed_comments = {u:[] for u in pop}
    reactions = {u:set() for u in pop}
    def direct(o):
        typ=raw.kind[o]
        if typ=='COMMIT': return 'MER' if o in raw.merge_targets else 'DEV'
        return {'ISSUE':'REP','PULL':'DEV','REVIEW':'REV'}.get(typ)
    for u,o,rel in raw.edges:
        if u not in pop: continue
        if rel=='AUTHORS':
            d=direct(o)
            if d: fixed_direct[u].add(d)
            elif raw.kind[o]=='COMMENT': fixed_comments[u].append(o)
        elif rel=='REACTS' and raw.kind[o] in ('ISSUE','PULL','REVIEW','COMMENT'):
            reactions[u].add(o)
    def evaluate(u, received):
        S=set(received)
        require(u in pop and S<=missing, 'Local raw domain changed')
        roles=set(fixed_direct[u])
        for o in S:
            d=direct(o)
            if d: roles.add(d)
        comments=(*fixed_comments[u], *(o for o in S if raw.kind[o]=='COMMENT'))
        for c in comments:
            for p in raw.parent[c]:
                own = (p in S) if p in missing else u in raw.authors[p]
                if own: roles.add(direct(p))
                elif model=='R' or raw.kind[p]=='ISSUE': roles.add('COM')
                elif model=='P' and raw.kind[p]=='PULL': roles.add('REV')
        if any((t not in S if t in missing else u not in raw.authors[t]) for t in reactions[u]):
            roles.add('CHE')
        return roles
    return evaluate,reactions


def regenerate_families(raw,model,checkpoint=lambda:None):
    local,reactions=local_predicate(raw,model)
    missing=tuple(raw.missing); M=set(missing); pop=tuple(sorted(raw.population(model)))
    anchor=raw.evaluate(model,{o:-1 for o in missing})
    families={}
    for u in pop:
        checkpoint(); q=anchor[u]
        require(local(u,())==q,'Independent local predicate disagrees with global raw anchor')
        options=[]
        if q in (set(),{'REP'}):
            old=(q=={'COM'})-(q=={'REP'})
            for o in missing:
                checkpoint(); after=local(u,(o,))
                if (after=={'COM'})-(after=={'REP'})-old==1:
                    options.append((o,))
        elif q in ({'CHE'},{'COM','CHE'}):
            targets=reactions[u]
            fixed_other=any(t not in M and u not in raw.authors[t] for t in targets)
            Q=tuple(sorted(targets&M))
            if not fixed_other and Q and all(raw.kind[t]=='COMMENT' for t in Q):
                if local(u,Q)=={'COM'}:
                    options=[Q]
                else:
                    for c in missing:
                        checkpoint()
                        if c not in Q and raw.kind[c]=='COMMENT' and local(u,(*Q,c))=={'COM'}:
                            options.append(tuple(sorted((*Q,c))))
        families[u]=tuple(sorted(set(options),key=lambda b:(len(b),b)))
    return {'families':families,'anchor_profiles':{u:sum(BITS[r] for r in q) for u,q in anchor.items()},
            'anchor_F':sum((q=={'COM'})-(q=={'REP'}) for q in anchor.values())}


def verify_family(raw,model,problem,checkpoint=lambda:None):
    independently=regenerate_families(raw,model,checkpoint)
    require(tuple(sorted(raw.population(model)))==tuple(problem['population']), 'Bundle population changed')
    require(tuple(raw.missing)==tuple(problem['missing']), 'Bundle missing universe changed')
    for key in ('families','anchor_profiles','anchor_F'):
        require(independently[key]==problem[key], 'Independent bundle mismatch: '+key)
    return {'status':'pass','family_count':sum(map(len,independently['families'].values())),
            'regeneration':'raw local-role sets, independent of production compiler'}


def replay_selected(raw,model,problem,selected):
    """Selected list [(recipient,bundle)] -> complete assignment + independent raw F."""
    assignment={o:-1 for o in raw.missing}; used_accounts=set(); used_objects=set()
    for u,b in selected:
        b=tuple(b)
        require(u not in used_accounts and b in problem['families'].get(u,()), 'Illegal recipient/column selection')
        require(not (set(b)&used_objects),'Shared object selected twice')
        used_accounts.add(u); used_objects.update(b)
        for o in b: assignment[o]=u
    profiles=raw.evaluate(model,assignment)
    F=sum((q=={'COM'})-(q=={'REP'}) for q in profiles.values())
    require(F==problem['anchor_F']+len(selected), 'Lifted complete raw assignment fails unit-gain correspondence')
    return {'status':'pass','assignment':assignment,'F':F,'positive_recipients':len(selected),
            'shared_complete_domain':True,'raw_replayed':True}
