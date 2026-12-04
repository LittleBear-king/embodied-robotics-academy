"""LR029: exact counts for independent synthetic rejection-policy checks."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json

TABLE = {
    "A": ((9,"C"),(8,"C"),(8,"W"),(7,"C"),(4,"W"),(2,"C")),
    "B": ((9,"W"),(8,"W"),(7,"C"),(3,"C"),(None,"N"),(9,"U")),
}


def require(ok,why):
    if not ok:
        raise ValueError(why)


def ratio(num,den):
    return F(num,den) if den else None


def summary(kept, rejected, n):
    a,e,u=map(kept.get,("C","W","U"))
    m=a+e+u
    return {"kept":kept,"rejected":rejected,"coverage":ratio(m,n),
            "known_risk":ratio(e,a+e),
            "risk_range":[ratio(e,m),ratio(e+u,m)] if m else None}


def exact_scan(rows,t):
    on=Counter({k:0 for k in ("C","W","U","N")})
    off=on.copy()
    mask=[]
    for score,label in rows:
        yes=score is not None and score>=t
        (on if yes else off)[label]+=1
        mask.append(yes)
    return summary(dict(on),dict(off),len(rows)),mask


def independent(rows,t):
    groups=Counter((score,label) for score,label in rows if score is not None)
    outs=Counter(label for _,label in rows)
    masks=(False,)*len(rows)
    # A bit index encoding is independent of first path's per-record comparison.
    bits=0
    supports=sorted({score for score,_ in groups})
    selected=set(supports[next((i for i,s in enumerate(supports) if s>=t),
                               len(supports)):])
    hit={k:sum(groups[(score,k)] for score in selected) for k in "CWUN"}
    for i,(score,_) in enumerate(rows):
        if score in selected:
            bits|=1<<i
    masks=[bool(bits & (1<<i)) for i in range(len(masks))]
    missed={k:outs[k]-hit[k] for k in "CWUN"}
    n=sum(hit.values())
    world_risks=[F(hit["W"]+sum(w),n) for w in product((0,1),repeat=hit["U"])] if n else []
    known=sum(hit[k] for k in ("C","W"))
    result={"kept":hit,"rejected":missed,"coverage":F(n,len(rows)),
            "known_risk":F(hit["W"],known) if known else None,
            "risk_range":[min(world_risks),max(world_risks)] if n else None}
    return result,masks


def report():
    a,b=TABLE["A"],TABLE["B"]
    mixes={"A":a,"B":b,"both":a+b,"A3B1":a*3+b,"A1B3":a+b*3}
    checked=0
    for _,rows in mixes.items():
        for t in range(-1,12):
            require(exact_scan(rows,t)==independent(rows,t),"independent check")
            checked+=1
    results={str(t):exact_scan(mixes["both"],t)[0] for t in (0,7,8,9,10)}
    expected={ "0":(F(11,12),F(2,5),[F(4,11),F(5,11)]),
               "7":(F(2,3),F(3,7),[F(3,8),F(1,2)]),
               "8":(F(1,2),F(3,5),[F(1,2),F(2,3)]),
               "9":(F(1,4),F(1,2),[F(1,3),F(2,3)]),
               "10":(F(0),None,None) }
    require({k:tuple(v[q] for q in ("coverage","known_risk","risk_range"))
             for k,v in results.items()}==expected,"exact report")
    shifted={k:exact_scan(mixes[k],7)[0]["known_risk"] for k in ("A3B1","A1B3")}
    require(shifted=={"A3B1":F(1,3),"A1B3":F(7,13)},"composition")
    unavailable=tuple((s,"U" if s==8 and l=="W" else l) for s,l in b)
    require(exact_scan(a+unavailable,8)[0]["known_risk"]==F(1,2),"lost reference")
    require(checked==65,"scope")
    return {"thresholds":results,"scenarios_checked":checked,"mix_shift":shifted,
            "A_at_7":exact_scan(a,7)[0],"B_at_7":exact_scan(b,7)[0]}


def main():
    p=ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),default=str,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
