# Scientific scope and structural conditions

## Fixed problem

The objective is the pooled maximum of the number of **COM-only** accounts minus the number of **REP-only** accounts over legal author completions. Counts are per-project and then summed. R counts present USER and BOT accounts; T/P count present USER accounts. Known BOT authors remain fixed evidence in T/P even though they are not eligible internal recipients.

The graph topology, object types, known authors and merge status are fixed. Each eligible missing-author object receives exactly one author: an eligible counted account or external. External is a real nonempty author set outside the counted population, not missing evidence. This module does not infer eligibility from timestamps or assert account-creation exclusions.

The fixed inputs satisfy the checked single-author and at-most-one-qualifying-parent conditions; every missing Comment has a qualifying parent. Direct routes are Issue→REP, Pull→DEV, Review→REV, unmerged Commit→DEV and merged Commit→MER. Own-parent membership has precedence for Comment routing. For another's parent, R assigns COM for Issue/Pull/Review; T assigns COM only for Issue; P assigns COM for Issue and REV for Pull. Other-Review Comments are neutral under T/P. Qualifying reactions to another's Issue/Pull/Review/Comment supply CHE.

## Exact local compilation, not a new optimizer

For a counted account u, let S_u be its received missing objects and let q_u be its roles when all missing objects are external. Completed nonemptiness and self-membership imply roles depend only on S_u and fixed graph facts. Legal completions correspond to pairwise-disjoint recipient sets, with remaining objects external. This is a direct specialization of the existing locality condition, not a new general locality theorem.

For `g(q)=1[q={COM}]−1[q={REP}]`, positive local changes have unit gain. Nonpositive recipient sets can be discarded, and positive sets can be reduced to inclusion-minimal positive bundles without creating object conflicts. Exact maximization therefore selects at most one minimal bundle per account, with each missing object used at most once: ordinary account/object-constrained set packing.

The role-specific contribution is the sound-and-complete compilation of those bundles:

1. A REP-only departure has a suitable singleton. Missing Commit/Pull/Review objects work; Comment eligibility depends on actual routing. Under T an other-Issue Comment works; under P other-Issue and other-Pull Comments work. Other-Review and T other-Pull Comments are neutral.
2. A new COM-only account must start empty, CHE-only or COM–CHE and can receive only Comments. Let Q be all its missing qualifying reaction targets; fixed other-author reactions preclude success. Required non-Comments also preclude success.
3. Partition missing Comments into productive (supplies COM), neutral (supplies no role) and harmful (supplies another role), evaluated with parents as at the all-external anchor. A required harmful Comment precludes success. Otherwise the minimal family is `{Q}` if the anchor already has COM or Q contains a productive Comment, and `{Q ∪ {c}: c productive}` otherwise. The empty family is impossible.

In R with all missing Comments qualifying, these reduce to productive singleton choices or the mandatory reaction-clearing set Q. Under T/P neutral mandatory targets may need an additional productive Comment; a P other-Pull target is harmful. Assigning a missing Pull can change an existing P REV route into DEV, so it is false to claim every individual coding-role label persists. The weaker Comment-only argument is sufficient to rule out COM-only success for those anchors.

These statements do not imply upward closure: extra objects can destroy a positive gain. They also do not imply every feasible typed event allocation lifts to a shared-author completion. Typed counts omit recipient compatibility and multi-object competition. Generic Boolean, integer or constrained-query encodings can represent the same set-allocation problem; no inability, speed advantage or new generic optimization method is claimed.

## Fixed-input exact solution and limits

All R and P positive families in the fixed corpus are singleton, so standard bipartite matching with an equal-size vertex cover certifies the optimum. T has one account with 37 alternative two-object bundles; enumerating no selection or one of these bundles produces an exhaustive 38-branch partition, each with an ordinary residual matching certificate. This is a corpus-verified tractability condition, not a general matching theorem for arbitrary role graphs. General instances can encode disjoint multi-object selection (including 3-dimensional matching).

The exact endpoints are R −18, T −326 and P −295. R's prior typed upper bound −18 is attained. The original T/P typed upper bound −286 has slack 40 and 9, respectively. The T exceptional graph's 38 branches all have gain 411; enumeration is retained even though it does not improve that optimum. These results quantify sharpness and routing-dependent structure, not a new ranking or a benchmark advantage.

A separate **post-hoc conditional** explanation splits missing Comments by parent type. With c_I Issue Comments and c_L Pull Comments, the refined bound is

```
base + min(t + c_I + 1[model=P] c_L, (r-f) + min(c_I, p-b)).
```

Here base is the completed-anchor difference; t counts missing Commit/Pull/Review objects; r and b are anchor REP-only and COM-only counts; f is the safe fixed-REP-only count and p is the safe possible-COM-only count from the model's role envelope. The refinement requires independently checked facts: every feasible new-COM bundle needs a productive Issue Comment, and REP departures use the stated object classes. In particular, no feasible candidate may already have anchor COM and clear CHE using only neutral Comments. That counterexample invalidates an unconditional `new COM events ≤ c_I` claim. All 200 fixed-input T/P rows satisfy the checked premise and the refinement equals the certified endpoint; this was an explanatory result obtained after exact optimization, not a preregistered universal bound.

This module addresses only REP/COM endpoints. It does not decide other role comparisons, update any ranking-status table, or claim causal, temporal or cross-platform generality. Fixture enumeration and endpoint regression validate implementations; they do not replace the structural arguments or extend the input population.
