import json
import sys
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def transfer(t,x,v,first,second):
    end=0
    pos=Q(x+v*t)
    vel=Q(v)
    for dt,g in (first,second):
        start,end=end,end+dt
        limit=min(t,end)
        if limit>start:
            vel+=g*(limit-start)
            pos+=Q(g*((t-start)**2-(t-limit)**2),2)
    return pos,vel

def pair(xv):
    return list(map(str,xv))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","counts","rows"} and d["version"]=="Z096.paper.1","root")
    need(len(d["rows"])==1800,"length")
    hand=dict(final_left_zero=216,only_end_cancel=144,order_same=360)
    need(d["counts"]==hand,"hand totals")
    counts=dict.fromkeys(hand,0)
    for i,(x,v,h,k,a,b,n) in enumerate(product((-1,0,1),(-1,0,1),(1,2),(1,2),range(-2,3),range(-2,3),(1,2))):
        row=d["rows"][i]
        need(all(type(z) is int for z in row["input"]),f"row {i} types")
        t=h+k
        exact=[transfer(q,x,v,(h,a),(k,b)) for q in [h,t]]
        err=[Q(a*h*h,2*n),Q(a*h*h+b*k*k,2*n)]
        reverse=transfer(t,x,v,(k,b),(h,a))
        need(reverse[1]==exact[-1][1] and exact[-1][0]-reverse[0]==(a-b)*h*k,
             f"row {i} reversal invariants")
        counts["final_left_zero"]+=err[-1]==0
        counts["only_end_cancel"]+=err[-1]==0 and err[0]!=0
        counts["order_same"]+=reverse[0]==exact[-1][0]
        need(row==dict(input=[x,v,h,k,a,b,n],exact=list(map(pair,exact)),
                       left=[pair((xx-dd,vv)) for (xx,vv),dd in zip(exact,err)],
                       right=[pair((xx+dd,vv)) for (xx,vv),dd in zip(exact,err)],
                       reverse_end=pair(reverse)),f"row {i} differs")
        if (x,v,h,k,a,b,n)==(1,-1,1,2,2,-1,1):
            need(row["exact"]==[["1","1"],["1","-1"]] and
                 row["left"][-1]==["2","-1"] and row["right"][-1]==["0","-1"] and
                 row["reverse_end"]==["-5","-1"],"hand pulse pair")
        if (x,v,h,k,a,b,n)==(0,0,1,1,1,-1,1):
            need(row["exact"]==[["1/2","1"],["1","0"]] and row["left"]==[["0","1"],["1","0"]],
                 "hand end cancellation")
    need(counts==hand,"independent counts")
    print("Z096: 1800 independent integral/area error checks; 216 zero-end, 144 cancellation, 360 order ties")

if __name__=="__main__":
    main()
