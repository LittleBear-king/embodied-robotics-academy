import argparse
import itertools
import json
from pathlib import Path

PERIOD=360


def intersects(p,q,r,s):
    return max(p,r)<=min(q,s)


def solve(start,goals,lo,hi,blocked=(),unknown=()):
    if lo>hi or not lo<=start<=hi:
        return ["INVALID_START",[],[],None]
    choices=[]
    for name,target in goals:
        k0=-((target-lo)//PERIOD)
        k1=(hi-target)//PERIOD
        for k in range(k0,k1+1):
            lift=target+PERIOD*k
            a,b=sorted((start,lift))
            label="BLOCKED" if any(intersects(a,b,c,d) for c,d in blocked) else (
                  "UNKNOWN" if any(intersects(a,b,c,d) for c,d in unknown) else "CLEAR")
            choices.append([name,lift,lift-start,label])
    choices.sort(key=lambda c:(abs(c[2]),c[0],c[1]))
    if not choices:
        return ["NO_LIFT",[],[],None]
    good=[c for c in choices if c[3]=="CLEAR"]
    if not good:
        return ["NO_VERIFIED" if any(c[3]=="UNKNOWN" for c in choices) else "BLOCKED",
                choices,[],None]
    best=abs(good[0][2])
    status="BEST_KNOWN_ONLY" if any(c[3]=="UNKNOWN" and abs(c[2])<=best for c in choices) else "VERIFIED"
    return [status,choices,[[name,k] for name,k,d,s in good if abs(d)==best],best]


def report():
    return {
      "cards":{
        "arc_trap":solve(170,[("A",-170)],-175,175),
        "disconnected":solve(170,[("A",-170)],-175,175,[(-10,10)]),
        "other_branch":solve(170,[("A",-170),("B",130)],-175,175,[(-10,10)]),
        "multiple_turns":solve(350,[("A",10)],0,400),
        "unknown_shorter":solve(350,[("A",10)],0,400,(),[(355,365)]),
        "only_unknown":solve(350,[("A",10)],300,400,(),[(355,365)]),
        "closed_touch":solve(0,[("A",20)],0,90,[(20,30)]),
        "half_tie":solve(0,[("A",180)],-180,180),
        "no_lift":solve(0,[("A",180)],-100,100),
        "bad_start":solve(110,[("A",20)],0,100),
        "no_movement":solve(0,[("A",360)],0,0),
        "known_precedence":solve(0,[("A",40)],0,90,[(20,20)],[(10,10)]),
      },
      "grid":[[p,q,lo,hi,mask,solve(p,[("A",q)],lo,hi,
                        [(-10,10)] if mask&1 else (),[(160,175)] if mask&2 else ())]
              for p,q,(lo,hi),mask in itertools.product((-170,-30,0,170,200),
              (-170,0,30,180),((-175,175),(-180,400)),range(4))],
      "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","trajectory":"NOT_PLANNED",
      "real_collision":"NOT_CHECKED","control":"NOT_AUTHORIZED",
    }


def main():
    p=argparse.ArgumentParser();p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    result=report()
    a.new_dir.mkdir(exist_ok=False)
    (a.new_dir/"report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
