import json
import sys
from collections import Counter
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
    need(set(d)=={"version","counts","rows","anchors"} and d["version"]=="Z093.paper.1","root")
    need(len(d["rows"])==1176,"length")
    need(d["counts"]==dict(Aneg=318,Bneg=102,Azero=84,Bzero=60,interior=612),"hand counts")
    need(d["anchors"]==[["-1/2","5/2"],["5/2","-1/2"],["1","1"],
                         ["3/2","1/2"],["2","0"],["0","2"]],"hand anchors")
    counts=Counter()
    for i,(L,u,v,x,y,c) in enumerate(product((2,4),(1,2),(1,2),range(-1,6),range(-1,6),(-2,0,2))):
        midpoint=F(L,2)
        total=u+v
        # Solve from a signed central moment, then recover left/right via sum and difference.
        load_about_center=-(x-midpoint)*u-(y-midpoint)*v+c
        diff=-load_about_center/midpoint
        left,right=(total-diff)/2,(total+diff)/2
        arm=midpoint-load_about_center/total
        if arm<0: label="Bneg"
        elif arm>L: label="Aneg"
        elif arm==0: label="Bzero"
        elif arm==L: label="Azero"
        else: label="interior"
        expected=dict(input=[L,u,v,x,y,c],P=total,M=int(total*arm),R=[str(left),str(right)],
                      point=str(arm),net="0",moments=["0","0","0"],label=label)
        need(d["rows"][i]==expected and all(type(a) is int for a in d["rows"][i]["input"]),
             f"row {i} differs")
        need((-midpoint)*left+midpoint*right+load_about_center==0
             and left+right==total and (left<0 or right<0)==(not 0<=arm<=L),f"row {i} invariant")
        counts[label]+=1
    need(dict(counts)==d["counts"],"independent counts")
    print("Z093: 1176 independent midpoint/equivalent-point rows; hand anchors and five classes verified")

if __name__=="__main__":
    main()
