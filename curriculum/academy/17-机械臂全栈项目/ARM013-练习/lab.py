"""Fictional two-support statics only, no sizing, hardware or control."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

FRAME="paper-shaft-cut-v1"

def reaction(span,force,x,moment):
    b=F(force*x-moment,span)
    return F(force)-b,b

def audit(span,force,x,couple=(0,0,0),frame=FRAME,contact="signed_pair"):
    if frame!=FRAME or contact not in ("signed_pair","up_only"):
        return dict(state="CONTEXT_REJECT")
    if type(span) is not int or span<=0:
        return dict(state="DEGENERATE_SPAN")
    if any(v is None for v in (force,x,couple)):
        return dict(state="MISSING_LOAD_EVIDENCE")
    def triplet(t):
        return isinstance(t,(tuple,list)) and len(t)==3 and all(type(i) is int for i in t) and t[0]<=t[1]<=t[2]
    if (not all(map(triplet,(force,x,couple))) or force[0]<0):
        return dict(state="LOAD_INPUT_REJECT")
    outputs=[reaction(span,p,h,m) for p,h,m in product(*[(v[0],v[2]) for v in (force,x,couple)])]
    middle=reaction(span,force[1],x[1],couple[1])
    lo=tuple(map(min,zip(*outputs)))
    hi=tuple(map(max,zip(*outputs)))
    return dict(state="CONTACT_UNPROVEN" if contact=="up_only" and min(lo)<0 else "PAPER_REACTIONS",
                A=[str(lo[0]),str(middle[0]),str(hi[0])],
                B=[str(lo[1]),str(middle[1]),str(hi[1])],
                peak_abs=[str(max(-l,h)) for l,h in zip(lo,hi)])

def v(n):return (n,n,n)

def report():
    return dict(contract="ARM013-paper-v1",hardware="NOT_RUN",cases={
        "inside":audit(4,v(12),v(2)),
        "end_overhang":audit(4,v(12),v(6)),
        "wide_keep_overhang":audit(8,v(12),v(10)),
        "wide_keep_force_coordinate":audit(8,v(12),v(6)),
        "left_extreme":audit(4,v(12),v(-3)),
        "pure_couple":audit(4,v(0),v(0),v(8)),
        "combined_range":audit(4,(10,12,14),(5,6,7),(-4,0,4)),
        "up_only_model":audit(4,v(12),v(6),contact="up_only"),
        "zero_span":audit(0,v(12),v(6)),
        "unknown_arm":audit(4,v(12),None),
        "wrong_frame":audit(4,v(12),v(6),frame="paper-tool"),
        "invalid_range":audit(4,(12,14,10),v(6)),
    })

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
