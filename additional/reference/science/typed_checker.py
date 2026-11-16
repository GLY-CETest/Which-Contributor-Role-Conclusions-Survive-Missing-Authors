"""Independent typed arithmetic checker using explicit 64-mask compatibility.

Does not import typed_bounds or any scientific evaluator. Existing independently
replayed raw-oracle endpoints are immutable evidence, never optimizer inputs.
"""


def verify(result, audit, supplies, oracle):
    if result["status"] == "pending_review":
        return {"status": "not_applicable_unreviewed_premise", "oracle_checked": False}
    base_rep = base_com = forced_rep = possible_com = 0
    for person, base in audit["anchor_profiles"].items():
        low = audit["floor_profiles"][person]
        high = audit["ceiling_profiles"][person]
        compatible = [q for q in range(64) if (q | low) == q and (q | high) == high]
        if base not in compatible:
            raise ValueError("Independent checker: anchor incompatibility")
        base_rep += base == 2
        base_com += base == 16
        forced_rep += compatible == [2]
        possible_com += 16 in compatible
    comments = supplies["COMMENT"]
    noncomment_coding = supplies["COMMIT"] + supplies["PULL"] + supplies["REVIEW"]
    expected_params = {"r": base_rep, "b": base_com, "f": forced_rep,
                       "p": possible_com, "c": comments, "t": noncomment_coding}
    if result["parameters"] != expected_params:
        raise ValueError("Independent parameter mismatch")
    object_capacity = noncomment_coding + comments
    arrival_capacity = min(comments, possible_com-base_com)
    recipient_capacity = base_rep-forced_rep+arrival_capacity
    if result["capacities"] != {"non_issue_object_supply": object_capacity,
                               "REP_departure_capacity": base_rep-forced_rep,
                               "new_COM_capacity": arrival_capacity,
                               "combined_recipient_capacity": recipient_capacity,
                               "positive_gain_cap": min(object_capacity, recipient_capacity)}:
        raise ValueError("Independent capacity decomposition mismatch")
    upper = base_com-base_rep+min(object_capacity, recipient_capacity)
    baseline = audit["queries"]["REP_only_gt_COM_only"]["L1"]
    expected_low = baseline["lower"]
    expected_high = min(baseline["upper"], upper)
    if (result["typed_upper"], result["lower"], result["upper"]) != (upper, expected_low, expected_high):
        raise ValueError("Independent typed formula/intersection mismatch")
    verdict = "universal_true" if expected_high < 0 else "universal_false" if expected_low >= 0 else "unresolved"
    if result["classification"] != verdict:
        raise ValueError("Independent classification mismatch")
    receipt = {"status": "pass", "oracle_checked": False,
               "independence": "64-mask role compatibility; separate capacity arithmetic; immutable previous raw oracle"}
    if oracle.get("status") == "complete" and oracle.get("exact") is True:
        endpoints = oracle["extrema"]["REP_only_gt_COM_only"]
        if not expected_low <= endpoints["min"] <= endpoints["max"] <= expected_high <= upper:
            raise ValueError("Typed bound contradicted by completed independent raw oracle")
        if "max_assignment" not in endpoints:
            raise ValueError("Oracle endpoint lacks complete attaining assignment reference")
        receipt.update(oracle_checked=True, oracle_min=endpoints["min"], oracle_max=endpoints["max"],
                       typed_upper_matches_oracle_max=upper == endpoints["max"],
                       cumulative_upper_matches_oracle_max=expected_high == endpoints["max"],
                       new_upper_sharpness_over_L1=baseline["upper"] > endpoints["max"] == expected_high,
                       attainment_source="existing independently replayed oracle max_assignment, not a new typed witness")
    return receipt
