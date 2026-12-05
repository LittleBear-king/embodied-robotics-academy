import json
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path

def walk(x0,v0,segments,n,mode):
    x,v=F(x0),F(v0)
    out=[]
    for span,g in segments:
        dt=F(span,n)
        for _ in range(n):
            new=v+g*dt
            if mode=="exact":
                x+=v*dt+g*dt*dt/2
            elif mode=="left":
                x+=v*dt
            else:
                x+=new*dt
            v=new
        out.append([str(x),str(v)])
    return out

def report():
    rows=[]
    zero=cancel=order_same=0
    for x,v,h,k,a,b,n in product((-1,0,1),(-1,0,1),(1,2),(1,2),range(-2,3),range(-2,3),(1,2)):
        seg=[(h,a),(k,b)]
        exact,left,right=[walk(x,v,seg,n,m) for m in ("exact","left","right")]
        rev=walk(x,v,seg[::-1],n,"exact")[-1]
        zero+=left[-1][0]==exact[-1][0]
        cancel+=left[-1][0]==exact[-1][0] and left[0][0]!=exact[0][0]
        order_same+=rev[0]==exact[-1][0]
        rows.append(dict(input=[x,v,h,k,a,b,n],exact=exact,left=left,right=right,reverse_end=rev))
    return dict(version="Z096.paper.1",rows=rows,
                counts=dict(final_left_zero=zero,only_end_cancel=cancel,order_same=order_same))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
