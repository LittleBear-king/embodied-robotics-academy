import json
import sys
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

SIGN=tuple(product((-1,1),repeat=2))
CS=(Q(-1,2),Q(0),Q(1,2))
MODES=("shared","box","opposite")

def values(mu,a,b,c):
    return [mu+a*i+b*j+c*i*j for i,j in SIGN]

def encode(xs):
    return [None if v is None else str(v) for v in xs]

def fit(y,era,mode):
    if not era:
        return "wrong_era",None
    if None in y:
        return "incomplete",None
    m,a,b,c=[sum(v*weight(i,j) for v,(i,j) in zip(y,SIGN))/4 for weight in
             (lambda i,j:1,lambda i,j:i,lambda i,j:j,lambda i,j:i*j)]
    center=2*(b+c)
    radius=Q(0) if mode=="shared" else Q(1)
    lo,hi=center-radius,center+radius
    band="pass" if lo>=0 and hi<=4 else ("fail" if hi<0 or lo>4 else "unknown")
    return "recover",dict(fit=encode((m,a,b,c)),center=str(center),interval=encode((lo,hi)),band=band)

def report():
    rows=[]
    for a,b,c,g,mode,era,complete in product((-1,0,1),(0,1,2),CS,(0,2),MODES,(False,True),(False,True)):
        y=values(10+g,a,b,c)
        if not complete:
            y[-1]=None
        status,result=fit(y,era,mode)
        rows.append([a,b,str(c),g,mode,era,complete,encode(y),status,result])
    v=values(10,1,2,Q(1,2))
    moved=values(12,1,2,Q(1,2))
    laws=[[(i,i) for i in (-1,1)],list(product((-1,1),repeat=2)),[(i,-i) for i in (-1,1)]]
    anchors=dict(table=encode(v),paired=encode((v[1]-v[0],v[3]-v[2])),
                 moved=fit(moved,True,"shared")[1]["fit"],
                 variances=[str(Q(sum((u-z)**2 for u,z in law),len(law))) for law in laws],
                 center4=[fit(values(10,0,2,Q(0)),True,m)[1]["interval"] for m in MODES])
    return dict(version="Z089.paper.1",rows=rows,anchors=anchors,
                counts=dict(Counter(row[8] for row in rows)),
                bands=dict(Counter(row[9]["band"] for row in rows if row[9] is not None)))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
