import argparse
import itertools
import json
from pathlib import Path


def trace(h,start,out,moves):
    if h is None or out is None:
        return ["UNKNOWN",[]]
    if h<0 or abs(start-out)>h:
        return ["INVALID",[]]
    values=[out]
    for x in moves:
        out=min(max(out,x-h),x+h)
        values.append(out)
    return ["PAPER",values]


def pairs(h,targets,bias=0,cohort=True):
    if not cohort:
        return ["NOT_PAIRED",[]]
    vertices=[]
    for x in targets:
        rising=trace(h,x-2*h-1,x-h-1,[x])[1][-1]+bias
        falling=trace(h,x+2*h+1,x+h+1,[x])[1][-1]+bias
        vertices.append([x,rising,falling,falling-rising])
    return ["PAPER",vertices]


def report():
    return {"cards":{
        "major":pairs(2,[0,2,4]),"common_bias":pairs(2,[0,2,4],3),
        "wrong_cohort":pairs(2,[0,2,4],cohort=False),
        "reversal":trace(2,5,3,[4,3,2,1,0]),
        "minor":trace(2,5,3,[4,5,6,5]),
        "minor_gap":[trace(2,5,3,[4])[1][-1],trace(2,-4,-2,[4])[1][-1]],
        "no_gap":trace(0,0,0,[1,-1,3]),
        "bad_initial":trace(2,0,3,[0]),
        "unknown":trace(2,0,None,[4]),
    },
    "grid":[[h,x,e,u,v,trace(h,x,x+e,[u,v])] for h,x in itertools.product(range(3),range(-1,2))
        for e,u,v in itertools.product(range(-h,h+1),range(-2,3),range(-2,3))],
    "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","actual_backlash":"NOT_MEASURED",
    "scope":"IDEAL_RATE_INDEPENDENT_PLAY"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    r=report()
    a.new_dir.mkdir(exist_ok=False)
    (a.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
