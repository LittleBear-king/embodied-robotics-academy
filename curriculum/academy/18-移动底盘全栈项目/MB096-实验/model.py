"""Toy paper cards only. The row list is the planned slot list."""
import json
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path

GROUPS = tuple(product(("wide", "narrow"), ("light", "heavy")))
END = {"success", "timeout", "protect", "no_path", "failed_other", "unknown"}


def interval(pairs):
    if not pairs:
        raise ValueError("unplanned empty group")
    lo = hi = 0
    for reference, candidate in pairs:
        if reference not in (None, 0, 1) or candidate not in (None, 0, 1):
            raise ValueError("not a ternary observation")
        lo += (0 if candidate is None else candidate) - (1 if reference is None else reference)
        hi += (1 if candidate is None else candidate) - (0 if reference is None else reference)
    difference = [c-r for r, c in pairs if r is not None and c is not None]
    return (Fraction(lo,len(pairs)), Fraction(hi,len(pairs))), len(difference), (
        Fraction(sum(difference),len(difference)) if difference else None)


def judge(record, expected):
    actual, outcome = record
    if not isinstance(actual,str) or outcome not in END:
        raise ValueError("invalid side")
    if not expected:
        raise ValueError("undefined map")
    if actual != expected:
        return None,"wrong_map"
    if outcome == "unknown":
        return None,outcome
    return int(outcome == "success"),outcome


def render(value):
    return None if value is None else str(value)


def report(doc):
    if set(doc["maps"]) != {"wide","narrow"}:
        raise ValueError("map inventory")
    grouped = {g:[] for g in GROUPS}
    labels = {g:(Counter(),Counter()) for g in GROUPS}
    seen, excluded = set(), []
    for ident, site, load, reference, candidate in doc["blocks"]:
        key = (site,load)
        if key not in grouped or not isinstance(ident,str) or not ident or ident in seen:
            raise ValueError("invalid block identity")
        seen.add(ident)
        observations = []
        for pos, record in enumerate((reference,candidate)):
            value, reason = judge(record,doc["maps"][site])
            observations.append(value)
            labels[key][pos][reason] += 1
            if value is None:
                excluded.append([ident,("reference","candidate")[pos],reason])
        grouped[key].append(observations)
    rows, bounds = {}, []
    for key in GROUPS:
        pairs = grouped[key]
        span, complete, complete_only = interval(pairs)
        bounds.append(span)
        rows["/".join(key)] = {"planned":len(pairs), "complete":complete,
            "bounds":[render(v) for v in span], "complete_only":render(complete_only),
            "reference": dict(labels[key][0]), "candidate":dict(labels[key][1])}
    overall = {}
    for name, weights in doc["weights"].items():
        coeff = tuple(Fraction(w) for w in weights)
        if len(coeff) != len(bounds) or min(coeff) < 0 or sum(coeff) != 1:
            raise ValueError("weight policy")
        overall[name] = [render(sum(w*b[pos] for w,b in zip(coeff,bounds))) for pos in (0,1)]
    return {"groups":rows,"overall":overall,"excluded_sides":excluded}


if __name__ == "__main__":
    doc = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps(report(doc),sort_keys=True,ensure_ascii=False,indent=2))
