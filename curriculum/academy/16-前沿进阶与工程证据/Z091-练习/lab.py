import json
import sys
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

CHOICES=((0,1),(-1,1),(-1,0),(-2,-1))
WEIGHTS=(Q(0),Q(3,7),Q(1,2),Q(3,5),Q(1))

def gate(era,rs):
    if not era:
        return "wrong_era"
    if any(hi<0 for lo,hi in rs):
        return "fail"
    return "pass" if all(lo>=0 for lo,hi in rs) else "unknown"

def record(cs,ae,be,fe,w):
    cards=[
        ("A",ae,((1,2),(0,1)),(Q(1),Q(4))),
        ("B",be,((0,1),(1,1)),(Q(4),Q(1))),
        ("C",True,((0,1),cs),(Q(2),Q(5,2))),
        ("D",True,((0,1),(-2,-1)),(Q(0),Q(0))),
        ("E",False,((1,2),(1,2)),(Q(0),Q(0))),
        ("F",fe,((0,1),(0,0)),(Q(5),Q(5)))]
    ok={}
    rows=[]
    for name,era,rs,soft in cards:
        g=gate(era,rs)
        val=None
        if g=="pass":
            ok[name]=soft
            val=str(w*soft[0]+(1-w)*soft[1])
        rows.append([name,era,[list(z) for z in rs],[str(z) for z in soft],g,val])
    front=[i for i,xy in ok.items() if not any(
        all(u<=v for u,v in zip(pq,xy)) and pq!=xy for pq in ok.values())]
    costs={r[0]:Q(r[5]) for r in rows if r[0] in front}
    best=[k for k,s in costs.items() if s==min(costs.values())]
    return dict(input=[list(cs),ae,be,fe,str(w)],cards=rows,front=front,best=best)

def report():
    rows=[record(*vals) for vals in product(CHOICES,(False,True),(False,True),(False,True),WEIGHTS)]
    counts=Counter("".join(r["best"]) or "empty" for r in rows)
    return dict(version="Z091.paper.1",rows=rows,counts=dict(counts))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
