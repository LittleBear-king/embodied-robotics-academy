from fractions import Fraction as F
from pathlib import Path
import json


def cellset(rows):
    answer=set()
    for t,g in rows:
        if type(t) is not int or not isinstance(g,str) or not g or (t,g) in answer:
            raise ValueError("duplicate or invalid classroom cell")
        answer.add((t,g))
    return answer


def registry(rows):
    keys={}
    for row in rows:
        key=tuple(row["key"])
        need=cellset(row["need"])
        if not need or len(key)!=3 or key in keys:
            raise ValueError("invalid or duplicate paper template")
        keys[key]=need
    return keys


def partition(need,field,observed):
    hist=dict(X=0,U=0,C=0,H=0)
    if not need:
        raise ValueError("empty responsibility")
    obs={}
    for t,g,state in observed:
        if (t,g) in obs or state not in ("clear","hit"):
            raise ValueError("duplicate or invalid paper witness")
        obs[t,g]=state
    witness=[]
    for t,g in sorted(need):
        if (t,g) not in field:
            k="X"
        elif (t,g) not in obs:
            k="U"
        elif obs[t,g]=="clear":
            k="C"
        else:
            k="H"
        hist[k]+=1
        witness.append((t,g,k))
    status=("blocked" if hist["H"] else "outside" if hist["X"] else
            "missing" if hist["U"] else "paper complete")
    return dict(status=status, cells=witness,counts=hist,
                coverage=str(F(hist["C"]+hist["H"],len(need))),
                out_of_field=len(set(obs)-field))


def evaluate(templates,card):
    key=tuple(card["key"])
    if key not in templates:
        return {"status":"unregistered","coverage":None}
    if tuple(card["evidence"])!=key[:2]+(card["epoch"],):
        return {"status":"wrong identity","coverage":None}
    return partition(templates[key],cellset(card["field"]),card["observed"])


def report(fixture):
    index=registry(fixture["templates"])
    details={}
    for row in fixture["cards"]:
        name=row["id"]
        if name in details:
            raise ValueError("duplicate paper example")
        details[name]=evaluate(index,row)
    return dict(details=details, not_paper_complete={k:v["status"] for k,v in details.items()
                                                    if v["status"]!="paper complete"})


if __name__=="__main__":
    print(json.dumps(report(json.loads(Path(__file__).with_name("cases.json").read_text())),sort_keys=True))
