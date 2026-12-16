from fractions import Fraction as F
from itertools import product
import json

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def paired(before,after):
    need(before and len(before)==len(after),"pair size")
    a=dict(before); b=dict(after)
    need(len(a)==len(before) and len(b)==len(after) and a.keys()==b.keys(),"identity")
    need(all(type(x) is int and x in (0,1) for x in tuple(a.values())+tuple(b.values())),"binary")
    up=sum(a[i]==0 and b[i]==1 for i in a)
    down=sum(a[i]==1 and b[i]==0 for i in a)
    return F(up-down,len(a)),up,down

def cards(x):
    return tuple(enumerate(x))

def quadrant(g,d):
    return ("retain" if g>=F(-1,8) else "forget",
            "gain" if d>=F(1,4) else "no_gain")

def run():
    g0=(1,1,1,1,1,1,0,0); g1=(1,1,1,1,1,0,0,0); g2=(1,1,1,1,0,0,0,0)
    d0=(1,1,1,0,0,0,0,0); d1=(1,1,1,1,1,1,0,0); d2=(1,1,1,1,0,0,0,0)
    cases={}
    for i,g in enumerate((g1,g2),1):
        for j,d in enumerate((d1,d2),1):
            gd=paired(cards(g0),cards(g)[::-1]); dd=paired(cards(d0),cards(d)[::-1])
            cases[str(i)+str(j)]=[str(gd[0]),str(dd[0]),*quadrant(gd[0],dd[0])]
    need(cases=={"11":["-1/8","3/8","retain","gain"],"12":["-1/8","1/8","retain","no_gain"],
                 "21":["-1/4","3/8","forget","gain"],"22":["-1/4","1/8","forget","no_gain"]},"paper")
    n=0
    table=list(product((0,1),repeat=3))
    for a,b,c,d in product(table,repeat=4):
        gv=paired(cards(a),cards(b)[::-1]); dv=paired(cards(c),cards(d)[::-1])
        gn=sum(b)-sum(a); dn=sum(d)-sum(c)
        need(gv[0]==F(gn,3) and dv[0]==F(dn,3),"marginal reference")
        expected=("retain" if 8*gn>=-3 else "forget","gain" if 4*dn>=3 else "no_gain")
        need(quadrant(gv[0],dv[0])==expected,"threshold cross products")
        n+=1
    bads=(((),()),(((0,0),(0,1)),((0,0),(1,0))),(((0,0),),((1,0),)),
          (((0,False),),((0,1),)),(((0,0),),((0,None),)))
    rejected=0
    for a,b in bads:
        try:
            paired(a,b)
        except ValueError:
            rejected+=1
        else:
            raise ValueError("bad pair")
    swapped=paired(cards(g0),cards((1,1,1,1,0,0,1,1)))
    need(swapped==(F(0),2,2),"zero net turnover")
    print(json.dumps(dict(quadrants=cases,grid=n,rejected=rejected,
                          turnover=[str(swapped[0]),swapped[1],swapped[2]]),sort_keys=True))

if __name__=="__main__":
    run()
