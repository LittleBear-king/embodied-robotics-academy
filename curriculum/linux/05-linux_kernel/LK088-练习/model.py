"""Synthetic contract-row audit; no kernel, git, or device operations."""
import json
from pathlib import Path


def word(w):
    return type(w) is str and bool(w)


def exact_list(seq,want):
    return (type(seq) is list and all(word(x) for x in seq) and len(set(seq))==len(seq)
            and set(seq)==set(want))


def equal_or_unknown(x,expect):
    if x is None:
        return "unproved"
    if not word(x):
        raise ValueError("paper outcome")
    return "match" if x==expect else "different"


def review(environment,range,matrix,baseline,candidate,provenance,required_dependencies):
    if (type(environment) is not list or len(environment)!=3 or not all(word(x) for x in environment)
            or not matrix or not exact_list(range,matrix)
            or not exact_list(required_dependencies,required_dependencies)):
        raise ValueError("paper plan")
    for k,contract in matrix.items():
        if (not word(k) or contract["role"] not in ("fix","protect")
                or not all(word(contract[f]) for f in ("before","after"))
                or (contract["before"]==contract["after"])!=(contract["role"]=="protect")):
            raise ValueError("case contract")
    if not any(r["role"]=="fix" for r in matrix.values()):
        raise ValueError("no repair row")
    for label,card,build in (("baseline",baseline,"旧纸"),("candidate",candidate,"新纸")):
        if card["environment"]!=environment or card["build"]!=build:
            return label+"-identity",None,None
        if not exact_list(card["range"],range):
            return label+"-range",None,None
        if card["coverage"] is not True:
            return label+"-coverage",None,None
        if set(card["events"])-set(range):
            return label+"-extra",None,None
    upstream=word(provenance["upstream"]) and provenance["target"]==environment[1]
    deps=provenance["dependencies"]
    blocked=sorted(k for k in required_dependencies if deps.get(k)!="verified")
    ledger={}
    for id_ in range:
        c=matrix[id_]
        old=equal_or_unknown(baseline["events"].get(id_),c["before"])
        new=equal_or_unknown(candidate["events"].get(id_),c["after"])
        if old!="match":
            conclusion="baseline-unproved"
        elif new=="unproved":
            conclusion="candidate-unproved"
        elif new=="different":
            conclusion="fix-missed" if c["role"]=="fix" else "regression"
        else:
            conclusion="fixed" if c["role"]=="fix" else "preserved"
        ledger[id_]=(c["role"],old,new,conclusion)
    arts=(upstream,blocked)
    if not upstream or blocked:
        return "preflight",ledger,arts
    verdicts={row[-1] for row in ledger.values()}
    if verdicts & {"regression","fix-missed"}:
        return "blocked",ledger,arts
    if verdicts & {"baseline-unproved","candidate-unproved"}:
        return "incomplete",ledger,arts
    return "synthetic-range-passed",ledger,arts


def main():
    print(json.dumps(review(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
