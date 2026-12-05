import json
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","counts","bands","anchors","rows"} and d["version"]=="Z089.paper.1","root")
    need(len(d["rows"])==648,"row count")
    need(d["counts"]==dict(wrong_era=324,incomplete=162,recover=162),"hand counts")
    need(d["bands"]=={"pass":102,"unknown":48,"fail":12},"hand bands")
    need(d["anchors"]==dict(table=["15/2","21/2","17/2","27/2"],paired=["3","5"],
                           moved=["12","1","2","1/2"],variances=["0","2","4"],
                           center4=[["4","4"],["3","5"],["3","5"]]),"hand anchors")
    H=F(1,2)
    cub=[-H,H]
    vertices={"shared":[(-H,-H),(H,H)],
              "box":list(product(cub,cub)),"opposite":[(-H,H),(H,-H)]}
    seen=0
    for i,(a,b,c,g,mode,era,complete) in enumerate(product((-1,0,1),(0,1,2),(-H,F(0),H),
            (0,2),("shared","box","opposite"),(False,True),(False,True))):
        r=d["rows"][i]
        need(type(r) is list and len(r)==10,f"row {i} shape")
        need(all(type(v) is bool for v in r[5:7]),f"row {i} bool")
        need(r[:7]==[a,b,str(c),g,mode,era,complete],f"row {i} fields")
        left,right=2*b-2*c,2*b+2*c
        low_mean=10+g-a
        high_mean=10+g+a
        expected_raw=[str(low_mean-left/2),str(low_mean+left/2),str(high_mean-right/2),
                      str(high_mean+right/2) if complete else None]
        need(r[7]==expected_raw,f"row {i} raw")
        if not era or not complete:
            need(r[8:]==["wrong_era" if not era else "incomplete",None],f"row {i} gate")
            continue
        x0,x1,x2,x3=map(F,r[7])
        rm0,rm1=(x0+x1)/2,(x2+x3)/2
        df0,df1=x1-x0,x3-x2
        recovered=[(rm0+rm1)/2,(rm1-rm0)/2,(df0+df1)/4,(df1-df0)/4]
        need(recovered==[10+g,a,b,c],f"row {i} recovery")
        endpoints=[df1+u-v for u,v in vertices[mode]]
        flags=[0<=q<=4 for q in endpoints]
        lo,hi=min(endpoints),max(endpoints)
        # Even if all vertices are outside, the interval between them is possible.
        band="pass" if all(flags) else ("fail" if max(lo,F(0))>min(hi,F(4)) else "unknown")
        want=dict(center=str(df1),fit=[str(k) for k in recovered],interval=[str(lo),str(hi)],band=band)
        need(r[8:]==["recover",want],f"row {i} result")
        seen+=1
    need(seen==162,"released")
    print("Z089: independent pair/vertex verification 648 rows; 162 releases; hand anchors match")

if __name__=="__main__":
    main()
