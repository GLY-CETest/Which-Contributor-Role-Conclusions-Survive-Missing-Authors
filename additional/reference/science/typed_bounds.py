"""New L2 REP/COM typed supply; pure arithmetic over previously verified L1 input.

No graph evaluator, original package imports, solver or empirical IO.
Known-multi-author inputs remain pending review, even if the algebra is callable.
"""
QUERY = "REP_only_gt_COM_only"


def classify(lower, upper):
    return "universal_true" if upper < 0 else "universal_false" if lower >= 0 else "unresolved"


def compute(audit, missing_types, single_author_gate):
    if single_author_gate != "INPUT_PRECONDITIONS_PASS":
        return {"status": "pending_review", "reason": "Known multi-author layer proof not approved for typed supply"}
    anchor, floor, ceiling = audit["anchor_profiles"], audit["floor_profiles"], audit["ceiling_profiles"]
    if set(anchor) != set(floor) or set(anchor) != set(ceiling):
        raise ValueError("Role-table populations disagree")
    if len(anchor) != audit["population"] or sum(missing_types.values()) != audit["missing"]:
        raise ValueError("Typed count inputs disagree with frozen L1")
    if set(missing_types) != {"COMMIT", "COMMENT", "ISSUE", "PULL", "REVIEW"}:
        raise ValueError("Incomplete object-type count vector")
    if any(type(v) is not int or v < 0 for v in missing_types.values()):
        raise ValueError("Bad object supply")
    for u in anchor:
        if any(type(table[u]) is not int or not 0 <= table[u] <= 63 for table in (anchor, floor, ceiling)):
            raise ValueError("Bad role mask")
        if floor[u] & ~anchor[u] or anchor[u] & ~ceiling[u]:
            raise ValueError("Anchor outside envelope")
    r = sum(q == 2 for q in anchor.values())
    b = sum(q == 16 for q in anchor.values())
    f = sum(floor[u] == ceiling[u] == 2 for u in anchor)
    p = sum(floor[u] & ~16 == 0 and 16 & ~ceiling[u] == 0 for u in anchor)
    c = missing_types["COMMENT"]
    t = sum(missing_types[k] for k in ("COMMIT", "PULL", "REVIEW"))
    if r < f or p < b:
        raise ValueError("Negative recipient capacity")
    gain = min(t+c, (r-f)+min(c, p-b))
    upper = b-r+gain
    prior = audit["queries"][QUERY]["L1"]
    lower, cumulative_upper = prior["lower"], min(prior["upper"], upper)
    if lower > cumulative_upper or not lower <= b-r <= cumulative_upper:
        raise ValueError("Typed bound contradicts anchor or prior bound")
    final_class = classify(lower, cumulative_upper)
    newly_classified = prior["classification"] == "unresolved" and final_class != "unresolved"
    tightens = cumulative_upper < prior["upper"]
    return {"status": "computed_pending_independent_check", "query": QUERY,
            "formula": "b-r+min(t+c,(r-f)+min(c,p-b))",
            "parameters": {"r": r, "b": b, "f": f, "p": p, "c": c, "t": t},
            "capacities": {"non_issue_object_supply": t+c, "REP_departure_capacity": r-f,
                           "new_COM_capacity": min(c, p-b), "combined_recipient_capacity": (r-f)+min(c, p-b),
                           "positive_gain_cap": gain},
            "typed_upper": upper, "L1_lower": prior["lower"], "L1_upper": prior["upper"],
            "lower": lower, "upper": cumulative_upper, "classification": final_class,
            "new_universal_classification": newly_classified,
            "upper_tightened": tightens, "tightened_without_new_classification": tightens and not newly_classified,
            "exact": False, "witness": "not_constructed_by_typed_formula"}
