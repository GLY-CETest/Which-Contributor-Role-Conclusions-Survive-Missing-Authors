# R DEV–MER versus all six roles: necessary-resource certificate

## Scope

Fixed observed USER/BOT populations, graph topology, known authors, merge flags and R predicates; each missing eligible object receives exactly one author from its graph's population or EXTERNAL. Account–project occurrences are summed across graphs. The checked corpus has one known author per authored eligible object, at most one qualifying Issue/Pull/Review parent per Comment, and a qualifying parent for every missing Comment. Both programs enforce these conditions.

Let `q_u` be u's all-external-anchor role set and `S_u` its received missing objects. The objective is `F=H_all6−H_DEV–MER`; its anchor is −280. Different accounts' S sets are disjoint.

## Positive events

Write D={DEV,REP,MER,REV}. Under R:

1. `roles(u)∩D = (q_u∩D) ∪ {direct_role(o): o∈S_u, o is not a Comment}`. Own-parent Comments do not provide a missing direct role for free: a known-own parent already supplies it at the anchor; a missing parent must itself be received.
2. CHE cannot be newly created. Missing reaction targets are already nonself at the anchor, and making one self-authored only removes a witness. Qualifying CHE targets are Issue/Pull/Review/Comment, not Commit; a reaction to a Comment tests that Comment's author.
3. If COM was absent at the anchor, new COM requires a received missing Comment whose parent is not known-own and is not also received. A known-owned Comment on a missing parent already supplies COM at the anchor; receiving its parent can remove, not create, this other-author route.

For `g(q)=1[q=all6]−1[q={DEV,MER}]`, positive deltas are therefore exactly +1 and have two disjoint account classes:

- **Departure:** q={DEV,MER} and the account leaves that exact configuration. It cannot reach all6 because it cannot acquire CHE.
- **Entrant:** q contains CHE, q≠all6, and the account reaches all6.

For every completion, `F−F_anchor ≤ number of positive accounts`; negative deltas only reduce F. No assumption that all candidates are realizable is used.

## Necessary candidates and resources

Partition missing objects into five disjoint classes: DEV (Pull or nonmerged Commit), REP (Issue), MER (merged Commit), REV (Review), and COM (Comment). The last label denotes a resource type, not an assured COM role.

For a departure account u, let E_u contain missing Issues, missing Reviews, and missing Comments whose alone route lies outside {DEV,MER}. Every positive departure set intersects E_u, and each singleton in E_u is positive. Pulls/Commits add only already-present direct roles, CHE cannot be created, and new COM needs a missing Comment. This is a downward reduction, **not upward closure**: adding a missing parent can destroy a Comment's COM route.

For each potential entrant retain u only if every absent direct-role pool is nonempty, and, if COM was absent, some missing Comment has a parent not known-own. Set `N_u=(D\q_u) ∪ {COM if COM∉q_u}`. Every entrant must receive at least one object of each type in N_u. This test intentionally retains some jointly infeasible COM/CHE cases. That can only loosen an upper bound.

## All 31 resource-subset bounds

Choose any nonempty type subset T and let M_T contain its missing objects.

- Charge departure u if E_u is nonempty and `E_u⊆M_T`.
- Charge entrant candidate u if `N_u∩T≠∅`.
- Count every other candidate for free, regardless of local/joint feasibility.

Let c_T/f_T be charged/free candidate counts. Every charged positive account must receive an M_T object. Choosing one such object from each charged positive account yields distinct objects because an object cannot have two authors. Thus

`F ≤ F_anchor + f_T + min(c_T, |M_T|)`.

Every one of the 31 bounds is valid. Taking the minimum separately in each graph and summing remains valid; simultaneous attainment of these minima is not required. The fixed inputs yield 78 free allowance and 157 effective charged allowance, hence

`F ≤ −280 + 78 + 157 = −45 < 0`.

This is a full-domain strict-order certificate, not an exact maximum.

## Independently attained singleton lower bound

The producer generates every positive singleton edge, then computes a deterministic bipartite matching between objects and accounts and a vertex cover. The independent checker enumerates **all 3,167,046 object/account singleton pairs** with its separately implemented role-witness counts, checks the complete positive edge set, matching legality and an equal-cardinality cover. It independently evaluates the resulting complete shared-author assignment, including EXTERNAL for every unmatched object.

The 12,469 edges comprise **10,705 departure edges + 1,764 entrant edges**, not competing counts of the same family. The matching and cover both have size 226. The fresh deterministic witness gives H_DEV–MER=301 and H_all6=247, so F=−54. A prior frozen witness used 279/225 and also gave −54; these are different legal witnesses and their component counts must not be mixed. The portable programs do not read the prior witness or its reports.

Therefore only `−54 ≤ max F ≤ −45` is claimed. This brackets an unknown maximum; it is not an exact attainable interval, a claim every intermediate value is attainable, or a minimum assignment-budget result. No full-world enumeration or external optimizer is needed.
