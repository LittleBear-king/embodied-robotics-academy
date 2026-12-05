"""Finite paper inventory; this is not product or lot approval."""
from collections import Counter
from fractions import Fraction
from math import comb
import json
from pathlib import Path

def finite(values):
    count = Counter(values)
    total = sum(count.values())
    if not total or set(count)-{"pass","fail","conflict","wrong_version","unseen"}:
        raise ValueError("empty or invalid paper inventory")
    yes,no = count["pass"],count["fail"]
    unk = total-yes-no
    return {"pass":yes,"fail":no,"unknown":unk,
            "bounds":[str(Fraction(yes,total)),str(Fraction(yes+unk,total))],
            "all": "refuted" if no else ("unknown" if unk else "supported_on_inventory")}

def no_detection(n,k,draw):
    if any(type(x) is not int for x in (n,k,draw)) or n < 1 or not (0 <= k <= n and 0 <= draw <= n):
        raise ValueError("invalid closed inventory")
    return Fraction(comb(n-k,draw),comb(n,draw))

def report(doc):
    units,conditions = doc["units"],tuple(doc["conditions"])
    if not units or not conditions or len(set(conditions)) != len(conditions):
        raise ValueError("define inventory once")
    cells = {(u,c):set() for u in units for c in conditions}
    wrong = set()
    outside = 0
    for unit,version,condition,result in doc["observations"]:
        if result not in ("pass","fail"):
            raise ValueError("invalid label")
        key = (unit,condition)
        if key not in cells:
            outside += 1
        elif version != units[unit][1]:
            wrong.add(key)
        else:
            cells[key].add(result)
    status = {}
    for key, evidence in cells.items():
        status[key] = ("conflict" if len(evidence)>1 else next(iter(evidence))) if evidence else (
            "wrong_version" if key in wrong else "unseen")
    lots = sorted({batch for batch,version in units.values()})
    return {"total":finite(status.values()),"outside":outside,
            "groups":{batch:finite(v for (u,c),v in status.items() if units[u][0]==batch) for batch in lots},
            "conditions":{condition:finite(v for (u,c),v in status.items() if c==condition) for condition in conditions},
            "paper_draw_miss":str(no_detection(10,2,3)),
            "cells":[[u,c,state] for (u,c),state in sorted(status.items())]}

def input_fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(report(input_fixture()),sort_keys=True,indent=2))
