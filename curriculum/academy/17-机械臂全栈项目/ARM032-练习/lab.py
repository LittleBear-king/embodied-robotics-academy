import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

ARCS={"quarter":((1,0),(0,1)),"restricted":((1,0),(F(4,5),F(3,5)))}


def bound(a,b,arc):
    if a is None or b is None:
        return ["UNKNOWN",None,[]]
    p,q=ARCS[arc]
    if a==b==0:
        return ["COMPLETE_SYNTHETIC","0",["all"]]
    cand={}
    for key,(x,y) in zip(("start","end"),(p,q)):
        cand[key]=(a*x+b*y)**2
    for sign,tag in ((1,"aligned"),(-1,"anti_aligned")):
        x,y=sign*a,sign*b
        if p[0]*y-p[1]*x>0 and x*q[1]-y*q[0]>0:
            cand[tag]=a*a+b*b
    v=max(cand.values())
    return ["COMPLETE_SYNTHETIC",str(v),[k for k,value in cand.items() if value==v]]


def report():
    return {"cards":{name:bound(a,b,arc) for name,a,b,arc in (
             ("crest",3,4,"quarter"),("restricted",3,4,"restricted"),
             ("negative",-3,-4,"quarter"),("mixed",3,-4,"quarter"),
             ("tie",4,-4,"quarter"),("aligned_at_end",4,3,"restricted"),
             ("zero",0,0,"quarter"),("unknown",None,4,"quarter"),
             ("horizontal",5,0,"restricted"),
           )},
           "grid":[[a,b,arc,bound(a,b,arc)] for a,b,arc in itertools.product(range(-5,6),range(-5,6),ARCS)],
           "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","actual_torque":"NOT_MEASURED",
           "environment":"IDEAL_STATIC_GRAVITY_ONLY","output":"SQUARED_ABSOLUTE_HOLDING_MOMENT"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    result=report()
    a.new_dir.mkdir(exist_ok=False)
    (a.new_dir/"report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
