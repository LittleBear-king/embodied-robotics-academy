import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def check(ok,msg):
    if not ok: raise SystemExit(msg)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    refs={
     "limit":["PRIMARY_EXACT",["-1/3","2/3"],"-1/3",["0","1","0"],["0","-1"]],
     "view":["PRIMARY_EXACT",["-1/3","2/3"],"2/3",["1","0","1"],["-1","0"]],
     "tie":["PRIMARY_EXACT",["-1/3","2/3"],"0",["1/3","2/3","1/3"],["-1/3","-2/3"]],
     "cap_half":["PRIMARY_EXACT",["1/6","1/6"],"1/6",["1/2","1/2","1/2"],["-1/2","-1/2"]],
     "cap_tight":["NO_PRIMARY_IN_BOX",None,None,None,None],
     "cap_two_thirds":["PRIMARY_EXACT",["0","1/3"],"0",["1/3","2/3","1/3"],["-1/3","-2/3"]],
     "zero_target_limit":["PRIMARY_EXACT",["-1","1"],"-1",["-1","1","-1"],["1","-1"]],
     "zero_target_flat":["PRIMARY_EXACT",["-1","1"],"0",["0","0","0"],["0","0"]],
     "asymmetric_target":["PRIMARY_EXACT",["-2/3","1/3"],"1/3",["1","0","0"],["-1","0"]],
     "clipped_tie":["PRIMARY_EXACT",["1/6","1/6"],"1/6",["1/2","1/2","1/2"],["-1/2","-1/2"]],
    }
    check(r["cards"]==refs,"manual cards")
    grid={(x,y,F(c),g):data for x,y,c,g,data in r["grid"]}
    keys=set(itertools.product(range(-2,3),range(-2,3),map(F,("1/3","1/2","2/3","1")),
                               ("limit","view","balanced")))
    check(len(r["grid"])==len(keys)==300 and set(grid)==keys,"grid keys")
    for (x,y,c,g),data in grid.items():
        # q2 is free; all box endpoints and the unconstrained norm minimizer lie on sixths.
        pool=[]
        for i in range(-int(6*c),int(6*c)+1):
            b=F(i,6); a=x-b; z=y-b
            if max(abs(a),abs(b),abs(z))<=c:
                pool.append((a,b,z))
        if not pool:
            check(data==["NO_PRIMARY_IN_BOX",None,None,None,None],"infeasible box")
            continue
        def order(v):
            m,n,o=v
            objective={"limit":-m,"view":-n,"balanced":-m-n}[g]
            return -objective,sum(t*t for t in v)
        best=min(pool,key=order)
        center=F(x+y,3)
        lo=center-pool[-1][1];hi=center-pool[0][1]
        check(data==["PRIMARY_EXACT",list(map(str,(lo,hi))),str(center-best[1]),
                     list(map(str,best)),list(map(str,(-best[0],-best[1])))],"independent pool")
    check(r["hardware"]=="NOT_RUN" and r["evidence"]=="SYNTHETIC_ONLY" and
          r["visibility"]=="SURROGATE_ONLY" and r["collision"]=="NOT_CHECKED" and
          r["horizon"]=="LOCAL_LINEAR_MODEL","scope")
    print("ARM029: 10 paper cards, 300 exact constrained cells, synthetic only")
