import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    values={
       "crest":["COMPLETE_SYNTHETIC","25",["aligned"]],
       "restricted":["COMPLETE_SYNTHETIC","576/25",["end"]],
       "negative":["COMPLETE_SYNTHETIC","25",["anti_aligned"]],
       "mixed":["COMPLETE_SYNTHETIC","16",["end"]],
       "tie":["COMPLETE_SYNTHETIC","16",["start","end"]],
       "aligned_at_end":["COMPLETE_SYNTHETIC","25",["end"]],
       "zero":["COMPLETE_SYNTHETIC","0",["all"]],
       "unknown":["UNKNOWN",None,[]],
       "horizontal":["COMPLETE_SYNTHETIC","25",["start"]],
    }
    check(r["cards"]==values,"manual cards")
    rows={(a,b,k):v for a,b,k,v in r["grid"]}
    keys=set(itertools.product(range(-5,6),range(-5,6),("quarter","restricted")))
    check(len(r["grid"])==len(keys)==242 and set(rows)==keys,"grid")
    for (a,b,k),res in rows.items():
        if a==b==0:
            want=["COMPLETE_SYNTHETIC","0",["all"]]
        else:
            # Derivative of a cos(theta)+b sin(theta) vanishes if tan(theta)=b/a.
            interior=a*b>0 and (k=="quarter" or abs(4*b)<abs(3*a))
            if interior:
                want=["COMPLETE_SYNTHETIC",str(a*a+b*b),["aligned" if a>0 else "anti_aligned"]]
            else:
                start=a*a
                end=b*b if k=="quarter" else F(4*a+3*b,5)**2
                value=max(start,end)
                want=["COMPLETE_SYNTHETIC",str(value),
                      [n for n,x in (("start",start),("end",end)) if x==value]]
        check(res==want,"independent derivative")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]=="NOT_RUN" and
          r["actual_torque"]=="NOT_MEASURED" and r["environment"]=="IDEAL_STATIC_GRAVITY_ONLY" and
          r["output"]=="SQUARED_ABSOLUTE_HOLDING_MOMENT","scope")
    print("ARM032: 9 synthetic cards, 242 continuous-arc cases, no hardware")
