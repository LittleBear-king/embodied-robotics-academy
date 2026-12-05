from fractions import Fraction as F
from pathlib import Path
import json


def rectangle(row):
    x0,x1,z0,z1=map(F,row)
    if not x0<x1 or not z0<z1:
        raise ValueError("invalid paper rectangle")
    return x0,x1,z0,z1


def crosses(body,obstacles,span):
    start,stop=map(F,span)
    if start>stop:
        raise ValueError("invalid paper sweep")
    if not body or not obstacles:
        raise ValueError("missing classroom shape")
    swept=[]
    fixed=list(map(rectangle,obstacles))
    for row in body:
        x0,x1,z0,z1=rectangle(row)
        swept.append((x0+start,x1+stop,z0,z1))
    return any(max(l,L)<=min(r,R) and max(b,B)<=min(t,T)
               for l,r,b,t in swept for L,R,B,T in fixed)


def compare(case):
    out={}
    for q in case["queries"]:
        obstacles,span=q["obstacles"],q["span"]
        ref=crosses(case["body"],obstacles,span)
        categories={}
        for name,shape in case["proxies"].items():
            answer=crosses(shape,obstacles,span)
            categories[name]=("both hit" if answer else "both clear") if answer==ref else (
                "extra hit" if answer else "missed hit")
        out[q["id"]]=dict(reference=ref,comparison=categories)
    return out


if __name__=="__main__":
    card=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(compare(card),sort_keys=True))
