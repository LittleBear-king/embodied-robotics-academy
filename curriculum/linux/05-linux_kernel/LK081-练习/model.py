"""Pure paper audit; does not read or configure any actual diagnostics."""
import json
from pathlib import Path


def nat(n):
    return type(n) is int and n>=0


def evaluate(environment,catalog,approved,selection,budget,baseline,receipt,observation,restored):
    def valid_sites(x):
        return (type(x) is list and all(type(s) is str and s in catalog for s in x)
                and len(set(x))==len(x))

    pre=baseline["enabled"]
    candidates=selection["sites"]
    window=baseline["window"]

    def valid_window(x):
        return (type(x) is list and len(x)==2 and type(x[0]) is str and bool(x[0])
                and nat(x[1]) and x[1]>0)

    def aligned(card):
        return (card is not None and card["environment"]==environment
                and valid_sites(card["enabled"]))

    if (type(environment) is not list or len(environment)!=3
            or any(type(v) is not str or not v for v in environment)
            or any(type(k) is not str or not k or not nat(v) for k,v in catalog.items())
            or not all(nat(budget[k]) for k in ("sites","lines"))
            or not valid_window(window) or not valid_sites(pre)
            or not valid_sites(approved) or not approved or not nat(baseline["seen"])):
        raise ValueError("invalid paper contract")
    if selection["environment"]!=environment:
        decision="identity"
    elif not valid_sites(candidates) or set(candidates)!=set(approved):
        decision="scope"
    elif len(candidates)>budget["sites"] or sum(catalog[s] for s in candidates)>budget["lines"]:
        decision="budget"
    else:
        decision="allowed"
    shadow=set(pre)
    if decision=="allowed":
        shadow.update(candidates)
    proof="unknown"
    changes=None
    if aligned(receipt):
        effective=set(receipt["enabled"])
        changes=sorted(set(pre)^effective)
        proof="match" if effective==shadow else "diverged"
    delta=None
    if decision!="allowed" or proof!="match" or not changes:
        evidence="unattributed"
    elif (observation is None or not valid_window(observation["window"])
          or observation["window"]!=window or baseline["complete"] is not True
          or observation["complete"] is not True or not nat(observation["generated"])
          or not nat(observation["seen"]) or observation["generated"]!=observation["seen"]):
        evidence="incomplete"
    elif observation["generated"]>budget["lines"]:
        evidence="overrun"
    else:
        evidence="paired-count"
        delta=observation["seen"]-baseline["seen"]
    tail="unverified"
    if aligned(restored):
        tail="restored" if set(restored["enabled"])==set(pre) else "different"
    return decision,proof,changes,evidence,delta,tail


def main():
    print(json.dumps(evaluate(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
