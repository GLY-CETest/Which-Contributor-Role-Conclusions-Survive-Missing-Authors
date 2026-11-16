"""REP/COM complete minimal-positive-bundle compiler (new, parameterized).

No filesystem, old research-package imports, solver, or raw checker. Input is
an already validated CompiledSlice-like structural view. Known author sets are
preserved; multi-author and multi-parent inputs are rejected, never repaired.
"""

DEV, REP, MER, REV, COM, CHE = 1, 2, 4, 8, 16, 32
HARMFUL = DEV | REP | MER | REV
QUERY = 'REP_only_gt_COM_only'


def require(ok, detail):
    if not ok: raise ValueError(detail)


def compile_families(view, model, expected_anchor=None, checkpoint=lambda: None):
    require(model in ('R','T','P'), 'Unknown interpretation')
    require(all(len(a)<=1 for a in view.known.values()), 'Bundle theorem requires single known authors')
    require(all(len(p)<=1 for p in view.parents.values()), 'Bundle theorem requires at most one qualifying parent')
    pop = tuple(sorted(view.population(model)))
    missing = tuple(view.missing)
    missing_set = set(missing)
    require(set(view.known)==set(view.kinds), 'Incomplete structural author table')
    require(missing_set=={o for o,a in view.known.items() if not a}, 'Missing universe changed')

    def direct(o):
        typ = view.kinds[o]
        if typ=='COMMIT': return MER if o in view.merged else DEV
        return {'PULL':DEV,'ISSUE':REP,'REVIEW':REV}.get(typ,0)

    def comment_route(c, u):
        parents = view.parents.get(c, ())
        if not parents: return 0
        parent = next(iter(parents))
        if u in view.known[parent]: return direct(parent)
        # A missing parent at the all-external anchor is attributed to external,
        # not authorless. All completed parents are nonempty in R/T/P.
        kind = view.kinds[parent]
        return COM if model=='R' or kind=='ISSUE' else REV if model=='P' and kind=='PULL' else 0

    anchor = {u:0 for u in pop}
    for o, authors in view.known.items():
        checkpoint()
        for u in authors:
            if u in anchor:
                anchor[u] |= direct(o)
                if view.kinds[o]=='COMMENT': anchor[u] |= comment_route(o,u)
    for u in pop:
        if any(t in missing_set or u not in view.known[t] for t in view.reacts.get(u,())):
            anchor[u] |= CHE
    if expected_anchor is not None:
        normalized = {int(u):mask for u,mask in expected_anchor.items()}
        require(anchor==normalized, 'Bundle anchor disagrees with prior independently verified anchor')

    comments = tuple(o for o in missing if view.kinds[o]=='COMMENT')
    coding = tuple(o for o in missing if view.kinds[o] in ('COMMIT','PULL','REVIEW'))
    families, reasons = {}, {}
    for u in pop:
        checkpoint()
        q = anchor[u]
        alternatives = []
        if q==REP:
            alternatives = [(o,) for o in coding]
            alternatives += [(c,) for c in comments if comment_route(c,u) & ~REP]
            reason = 'REP-only departure: all positive singletons'
        elif q==0:
            alternatives = [(c,) for c in comments if comment_route(c,u)==COM]
            reason = 'empty anchor: productive Comment singletons'
        elif q in (CHE,COM|CHE):
            targets = view.reacts.get(u,())
            fixed_other = any(t not in missing_set and u not in view.known[t] for t in targets)
            Q = tuple(sorted(t for t in targets if t in missing_set))
            if fixed_other:
                reason = 'blocked by fixed other-author reaction witness'
            elif not Q:
                reason = 'no removable missing reaction targets'
            elif any(view.kinds[t]!='COMMENT' or comment_route(t,u)&HARMFUL for t in Q):
                reason = 'reaction target needs a non-Comment or harmful Comment'
            elif q==(COM|CHE) or any(comment_route(t,u)==COM for t in Q):
                alternatives = [Q]
                reason = 'all removable reaction targets suffice'
            else:
                alternatives = [tuple(sorted((*Q,c))) for c in comments if c not in Q and comment_route(c,u)==COM]
                reason = 'all neutral reaction targets plus each productive Comment'
        else:
            reason = 'anchor cannot have positive REP/COM gain'
        families[u] = tuple(sorted(set(alternatives), key=lambda b:(len(b),b)))
        reasons[u] = reason
        for b in families[u]:
            require(b and len(set(b))==len(b) and set(b)<=missing_set, 'Malformed bundle')
    return {'query':QUERY,'model':model,'population':pop,'missing':missing,
            'anchor_profiles':anchor,'anchor_F':sum((q==COM)-(q==REP) for q in anchor.values()),
            'families':families,'family_reasons':reasons,
            'complete_under_theorem_preconditions':True,
            'family_count':sum(map(len,families.values())),
            'multi_bundle_recipients':sum(any(len(b)>1 for b in fam) for fam in families.values())}
