import argparse
import itertools
import json
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    cards={
        "major":["PAPER",[[0,-2,2,4],[2,0,4,4],[4,2,6,4]]],
        "common_bias":["PAPER",[[0,1,5,4],[2,3,7,4],[4,5,9,4]]],
        "wrong_cohort":["NOT_PAIRED",[]],
        "reversal":["PAPER",[3,3,3,3,3,2]],
        "minor":["PAPER",[3,3,3,4,4]],
        "minor_gap":[3,2],
        "no_gap":["PAPER",[0,1,-1,3]],
        "bad_initial":["INVALID",[]],
        "unknown":["UNKNOWN",[]],
    }
    check(r["cards"]==cards,"manual cards")
    rows={(h,x,e,u,v):data for h,x,e,u,v,data in r["grid"]}
    keys={(h,x,e,u,v) for h,x in itertools.product(range(3),range(-1,2))
          for e,u,v in itertools.product(range(-h,h+1),range(-2,3),range(-2,3))}
    check(len(r["grid"])==len(keys)==675 and set(rows)==keys,"grid keys")
    for (h,x,e,u,v),d in rows.items():
        last=x;y=x+e;out=[y]
        for event in (u,v):
            # Explicit walk until the lower/upper face contacts; no clipping.
            for ix in range(last,event,1 if event>=last else -1):
                j=ix+(1 if event>=last else -1)
                if j-y>h:
                    y+=1
                if y-j>h:
                    y-=1
            out.append(y);last=event
        check(d==["PAPER",out],"integer walk")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]=="NOT_RUN" and
          r["actual_backlash"]=="NOT_MEASURED" and r["scope"]=="IDEAL_RATE_INDEPENDENT_PLAY","scope")
    print("ARM034: 9 paper cards, 675 discrete histories, synthetic only")
