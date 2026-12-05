"""Z023: fixed paper-only scalar backlash/dead-zone cards."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def play(past,x,h):
    lo,hi=x-h,x+h
    return min(hi,max(lo,past))


def dead(x,h):
    return x-min(h,max(-h,x))


def replay(points,initial,h):
    if h<0 or len(points)==0 or abs(initial-points[0])>h:
        raise ValueError("inconsistent launch")
    out=[initial]
    for x in points[1:]:
        out.append(play(out[-1],x,h))
    return out


def as_text(xs):
    return list(map(str,xs))


def run():
    x=[0,3,2,1,0,-3,-2,-1,0,3]
    y=replay(x,0,1)
    uncertain=[(F(-1),F(1))]
    for e in [F(1,2),F(3),F(2)]:
        uncertain.append(tuple(play(p,e,1) for p in uncertain[-1]))
    cases={}
    for name,variant,verified in (("direct",(0,0),True),("detour",(0,3,0),True),
                                  ("unknown_intermediate",(0,0),False),("distinct_epoch",(0,0),False)):
        cases[name]=dict(result=as_text(replay(variant,0,1)) if verified else None,
                         reason="admitted_path" if verified else "missing_path_certificate")
    return dict(x=as_text(x),play=as_text(y),dead=as_text(dead(e,1) for e in x),
                unknown_state_box=[as_text(a) for a in uncertain],cases=cases,
                zero_width=as_text(replay(x,0,0)),
                narrow_roundtrip=as_text(replay([3,2,3],2,1)))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
