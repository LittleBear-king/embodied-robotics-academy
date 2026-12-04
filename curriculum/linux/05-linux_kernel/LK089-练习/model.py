"""Offline toy authorization audit. Evaluates observed cards, not real requests."""
import json
from pathlib import Path


def word(x):
    return type(x) is str and bool(x)


def plainset(seq):
    return (type(seq) is list and all(word(x) for x in seq)
            and len(seq)==len(set(seq)))


def same_scope(seq,scope):
    return plainset(seq) and set(seq)==set(scope)


def verdict(row,allow,effect):
    if row is None:
        return "unproved"
    if type(row) is not list or len(row)!=2 or not all(word(x) for x in row):
        raise ValueError("paper response")
    outcome,observed=row
    if outcome=="deny" and observed!="none":
        return "effect-on-deny"
    if outcome!=("allow" if allow else "deny"):
        return "decision-drift"
    if observed != (effect if allow else "none"):
        return "effect-drift"
    return "match"


def review(environment,scope,roles,baseline,candidate,expected_effect,recovery):
    if (type(environment) is not list or len(environment)!=3 or not all(word(x) for x in environment)
            or not scope or not same_scope(scope,roles) or set(expected_effect)!=set(roles)
            or any(not word(x) or x=="none" for x in expected_effect.values())):
        raise ValueError("paper plan")
    seen=set()
    for r in roles.values():
        k=r["key"]
        if (type(k) is not list or len(k)!=4 or not all(word(x) for x in k) or tuple(k) in seen
                or type(r["before"]) is not bool or type(r["after"]) is not bool):
            raise ValueError("role identity")
        seen.add(tuple(k))
    if (not any(r["after"] for r in roles.values())
            or not any(r["before"] and not r["after"] for r in roles.values())
            or any(not r["before"] and r["after"] for r in roles.values())):
        raise ValueError("course requires preserving service and narrowing only")
    recovery_state="unverified"
    if (recovery is not None and recovery["environment"]==environment and recovery["build"]=="基线纸"
            and recovery["confirmed"] is True and plainset(recovery["allow_rows"])):
        original={id_ for id_,r in roles.items() if r["before"]}
        recovery_state="restored" if set(recovery["allow_rows"])==original else "different"
    for label,card,build in (("baseline",baseline,"基线纸"),("candidate",candidate,"新纸")):
        if card["environment"]!=environment or card["build"]!=build:
            return label+"-identity",None,recovery_state
        if not same_scope(card["scope"],scope) or set(card["responses"])-set(scope):
            return label+"-scope",None,recovery_state
        if card["covered"] is not True:
            return label+"-coverage",None,recovery_state
    ledger={}
    for id_ in scope:
        r=roles[id_]
        ledger[id_]=(verdict(baseline["responses"].get(id_),r["before"],expected_effect[id_]),
                     verdict(candidate["responses"].get(id_),r["after"],expected_effect[id_]))
    if any(x[0]!="match" for x in ledger.values()):
        tag="baseline-unproved"
    elif any(x[1] not in ("match","unproved") for x in ledger.values()):
        tag="blocked"
    elif any(x[1]=="unproved" for x in ledger.values()):
        tag="candidate-unproved"
    else:
        tag="paper-scope-passed"
    return tag,ledger,recovery_state


def main():
    print(json.dumps(review(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
