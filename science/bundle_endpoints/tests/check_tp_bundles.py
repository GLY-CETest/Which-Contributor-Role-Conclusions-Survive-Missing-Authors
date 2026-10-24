#!/usr/bin/env python3
"""New standard-library synthetic validation; no corpus or supplied imports."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import argparse
import hashlib
import json

HERE = None
EXT = "EXTERNAL"
ROLES = ("DEV", "REP", "MER", "REV", "COM", "CHE")
QUAL = {"Issue", "Pull", "Review"}
REACT = QUAL | {"Comment"}


def subsets(items):
    items = tuple(items)
    for k in range(len(items)+1):
        for values in combinations(items, k):
            yield frozenset(values)


def evaluate(graph, model, received):
    """Canonical complete assignment, using the actual own/other routes."""
    objects = graph["objects"]
    authors = {o: ("u" if o in received else EXT) if d["author"] is None else d["author"]
               for o, d in objects.items()}
    result = set()
    for o, d in objects.items():
        if authors[o] != "u":
            continue
        kind = d["kind"]
        if kind == "Issue": result.add("REP")
        elif kind == "Pull": result.add("DEV")
        elif kind == "Review": result.add("REV")
        elif kind == "Commit": result.add("MER" if d.get("merged") else "DEV")
        elif kind == "Comment":
            p = d.get("parent")
            if p not in objects or objects[p]["kind"] not in QUAL:
                continue
            parent_type = objects[p]["kind"]
            if authors[p] == "u":
                result.add({"Issue":"REP", "Pull":"DEV", "Review":"REV"}[parent_type])
            elif model == "R" or parent_type == "Issue":
                result.add("COM")
            elif model == "P" and parent_type == "Pull":
                result.add("REV")
    for target in graph["reactions"]:
        if objects[target]["kind"] in REACT and authors[target] != "u":
            result.add("CHE")
    return frozenset(result)


def contribution(roles):
    return int(roles == {"COM"}) - int(roles == {"REP"})


def compile_bundles(graph, model, anchor):
    """Closed form; no enumeration of subsets or local-world search."""
    objects = graph["objects"]
    missing = {o for o,d in objects.items() if d["author"] is None}
    comments = {o for o in missing if objects[o]["kind"] == "Comment"}

    def singleton_comment_role(c):
        p = objects[c].get("parent")
        if p not in objects or objects[p]["kind"] not in QUAL:
            return None
        kind = objects[p]["kind"]
        if objects[p]["author"] == "u":
            return {"Issue":"REP", "Pull":"DEV", "Review":"REV"}[kind]
        if kind == "Issue": return "COM"
        if model == "P" and kind == "Pull": return "REV"
        return None

    if anchor == {"REP"}:
        choices = {o for o in missing if objects[o]["kind"] in {"Commit","Pull","Review"}}
        choices |= {c for c in comments if singleton_comment_role(c) not in {None,"REP"}}
        return {frozenset([o]) for o in choices}, "reporter_singletons"
    if anchor == {"COM"} or not anchor <= {"COM","CHE"}:
        return set(), "excluded_anchor"
    required = set()
    for o in set(graph["reactions"]):
        if objects[o]["kind"] not in REACT: continue
        if o in missing: required.add(o)
        elif objects[o]["author"] != "u": return set(), "fixed_other_reaction"
    if not required <= comments:
        return set(), "noncomment_required"
    productive = {c for c in comments if singleton_comment_role(c) == "COM"}
    harmful = {c for c in comments if singleton_comment_role(c) not in {None,"COM"}}
    if required & harmful:
        return set(), "harmful_required"
    if "COM" in anchor or required & productive:
        assert required
        return {frozenset(required)}, "mandatory_core_suffices"
    return {frozenset(required | {c}) for c in productive}, "requires_productive_choice"


def baseline(mask):
    objects, reactions = {}, []
    for i,r in enumerate(ROLES):
        if not (mask >> i)&1: continue
        if r in {"DEV","REP","MER","REV"}:
            objects["base_"+r] = {"kind":{"DEV":"Commit","REP":"Issue","MER":"Commit","REV":"Review"}[r],
                                      "author":"u", "merged":r=="MER"}
        elif r == "COM":
            objects["base_issue"] = {"kind":"Issue", "author":"BOT"}
            objects["base_comment"] = {"kind":"Comment", "author":"u", "parent":"base_issue"}
        else:
            objects["base_reaction"] = {"kind":"Comment", "author":"BOT"}
            reactions.append("base_reaction")
    return {"counted_accounts":["u","v"], "known_bot_accounts":["BOT"],
            "objects":objects, "reactions":reactions}


def fixtures():
    for mask in range(64):
        for pkind in ("Issue","Pull","Review","Commit",None):
            for pauthor in (("u","v","BOT",None) if pkind else (None,)):
                for cauthor, rmask in product(("u","v","BOT",None), range(4)):
                    g=baseline(mask)
                    if pkind: g["objects"]["P"]={"kind":pkind,"author":pauthor}
                    g["objects"]["C"]={"kind":"Comment","author":cauthor,"parent":"P" if pkind else None}
                    if pkind and rmask&1: g["reactions"].append("P")
                    if rmask&2: g["reactions"].append("C")
                    yield f"route/{mask}/{pkind}/{pauthor}/{cauthor}/{rmask}",g
        for merged, react in product((False,True),repeat=2):
            g=baseline(mask);g["objects"]["K"]={"kind":"Commit","author":None,"merged":merged}
            if react:g["reactions"].append("K")
            yield f"commit/{mask}/{merged}/{react}",g
        # Different parent types give neutral/productive/harmful target mixtures.
        for parent1, author1, parent2, rmask, existing_com in product(
                ("Pull","Review",None),("v","BOT",None),("Issue","Review"),range(8),(False,True)):
            if parent1 is None and author1 is not None:continue
            g=baseline(mask)
            if parent1:g["objects"]["P1"]={"kind":parent1,"author":author1}
            g["objects"]["P2"]={"kind":parent2,"author":"BOT"}
            g["objects"]["P3"]={"kind":"Issue","author":"v"}
            for c,p in (("C1","P1" if parent1 else None),("C2","P2"),("C3","P3")):
                g["objects"][c]={"kind":"Comment","author":None,"parent":p}
            if existing_com:g["objects"]["known_C"]={"kind":"Comment","author":"u","parent":"P3"}
            for bit,c in enumerate(("C1","C2","C3")):
                if rmask>>bit&1:g["reactions"].append(c)
            yield f"mixed/{mask}/{parent1}/{author1}/{parent2}/{rmask}/{existing_com}",g


def check(name,g,model):
    missing={o for o,d in g["objects"].items() if d["author"] is None}
    anchor=evaluate(g,model,frozenset())
    positive=set();calls=0
    for s in subsets(missing):
        delta=contribution(evaluate(g,model,s))-contribution(anchor);calls+=1
        assert delta<=1,(name,model,"two-unit gain",s)
        if delta==1:positive.add(s)
    actual={s for s in positive if not any(t<s for t in positive)}
    compiled,reason=compile_bundles(g,model,anchor)
    assert actual==compiled,(name,model,g,actual,compiled)
    assert all(any(b<=s for b in compiled) for s in positive)
    return calls,len(positive),len(compiled),any(len(s)>1 for s in compiled),reason


def counterexamples():
    out=[]
    for parent in ("Review","Pull"):
        g=baseline(0)
        g["objects"].update({"N_parent":{"kind":parent,"author":"BOT"},
                             "I_parent":{"kind":"Issue","author":"v"},
                             "N":{"kind":"Comment","author":None,"parent":"N_parent"},
                             "C":{"kind":"Comment","author":None,"parent":"I_parent"}})
        g["reactions"]=["N"]
        out.append(("neutral_or_harmful_"+parent,g))
    g=baseline(1<<4)
    g["objects"].update({"review":{"kind":"Review","author":"BOT"},
                         "N":{"kind":"Comment","author":None,"parent":"review"}})
    g["reactions"]=["N"];out.append(("existing_COM_neutral_target",g))
    g=baseline(0)
    g["objects"].update({"issue":{"kind":"Issue","author":"v"},
                         "C":{"kind":"Comment","author":None,"parent":"issue"},
                         "fixed_target":{"kind":"Comment","author":"BOT","parent":"issue"}})
    g["reactions"]=["fixed_target"];out.append(("fixed_BOT_reaction",g))
    g=baseline(0)
    g["objects"].update({"pull":{"kind":"Pull","author":None},
                         "known_comment":{"kind":"Comment","author":"u","parent":"pull"}})
    out.append(("P_REV_not_persistent",g))
    results=[]
    for name,g in out:
        missing=sorted(o for o,d in g["objects"].items() if d["author"] is None)
        rows=[]
        for s in subsets(missing):
            rows.append({"received":sorted(s),**{j:sorted(evaluate(g,j,s)) for j in ("R","T","P")}})
        compiled={j:[sorted(b) for b in sorted(compile_bundles(g,j,evaluate(g,j,frozenset()))[0],key=lambda b:sorted(b))] for j in ("T","P")}
        results.append({"name":name,"graph":g,"all_local_states":rows,"compiled_minimal_bundles":compiled})
    assert results[0]["compiled_minimal_bundles"]=={"T":[["C","N"]],"P":[["C","N"]]}
    assert results[1]["compiled_minimal_bundles"]=={"T":[["C","N"]],"P":[]}
    assert results[2]["compiled_minimal_bundles"]=={"T":[["N"]],"P":[["N"]]}
    assert results[3]["compiled_minimal_bundles"]=={"T":[],"P":[]}
    assert results[4]["all_local_states"][0]["P"]==["REV"]
    assert results[4]["all_local_states"][1]["P"]==["DEV"]
    return results


def main():
    global HERE
    if not __debug__:
        raise SystemExit("Optimized mode is unsupported for assertion-based scientific fixtures.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("--out must be absent or empty")
    args.out.mkdir(parents=True,exist_ok=True)
    HERE=args.out
    totals={j:Counter() for j in ("T","P")};reasons={j:Counter() for j in totals}
    for name,g in fixtures():
        for j in totals:
            calls,positive,bundles,multi,reason=check(name,g,j)
            totals[j].update({"fixtures":1,"local_subset_evaluations":calls,"positive_sets":positive,
                              "minimal_bundles":bundles,"fixtures_with_multi_bundle":int(multi)})
            reasons[j][reason]+=1
    result={"status":"all exact-family, minimality, downward-reduction and named-counterexample checks passed",
            "scope":"new synthetic local fixtures; no empirical data or optimization", "totals":{j:dict(v) for j,v in totals.items()},
            "compiler_branch_counts":{j:dict(v) for j,v in reasons.items()},"counterexamples":counterexamples(),
            "script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (HERE/"TP_bundle_fixture_results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="counterexamples"},indent=2))


if __name__=="__main__":main()
