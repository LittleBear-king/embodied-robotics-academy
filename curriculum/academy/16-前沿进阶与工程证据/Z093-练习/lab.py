import json
import sys
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

def record(L,p1,p2,x1,x2,c):
    P=p1+p2
    M=p1*x1+p2*x2-c
    B=Q(M,L)
    A=P-B
    label=("Aneg" if A<0 else "Bneg" if B<0 else
           "Azero" if A==0 else "Bzero" if B==0 else "interior")
    total=A+B-P
    moments=[A*(0-s)+B*(L-s)-p1*(x1-s)-p2*(x2-s)+c for s in (0,L,Q(L,2))]
    return dict(input=[L,p1,p2,x1,x2,c],P=P,M=M,R=[str(A),str(B)],point=str(Q(M,P)),
                net=str(total),moments=list(map(str,moments)),label=label)

def report():
    rows=[record(*args) for args in product((2,4),(1,2),(1,2),range(-1,6),range(-1,6),(-2,0,2))]
    anchors=[record(*args)["R"] for args in
             [(4,1,1,5,5,0),(4,1,1,-1,-1,0),(4,1,1,0,4,0),
              (4,1,1,0,4,2),(4,1,1,0,0,0),(4,1,1,4,4,0)]]
    return dict(version="Z093.paper.1",rows=rows,
                counts=dict(Counter(r["label"] for r in rows)),anchors=anchors)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
