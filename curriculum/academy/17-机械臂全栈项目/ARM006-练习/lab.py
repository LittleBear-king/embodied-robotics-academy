"""Synthetic planar reach screening only, no device, collision or path interface."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

FRAME="paper-table-v1"
POINTS=(("P",(3,0)),("Q",(5,0)),("R",(5,3)),("S",(2,4)))
BASES=(("A",(0,0)),("B",(0,1)),("C",(3,0)))
L1,L2=5,3

def point_margin(dx,dy,e,l1=L1,l2=L2):
    lower=sum(max(F(0),abs(d)-e)**2 for d in (dx,dy))
    upper=sum((abs(d)+e)**2 for d in (dx,dy))
    inside=(l1-l2)**2
    outside=(l1+l2)**2
    def m(q):
        return min(q-inside,outside-q)
    middle=F(inside+outside,2)
    peak=max(lower,min(upper,middle))
    return lower,upper,min(m(lower),m(upper)),m(peak),m(dx*dx+dy*dy)


def compare(bases,points,frame,e):
    if frame!=FRAME:
        return dict(state="FRAME_REJECT")
    if type(e) is not F or e<0:
        return dict(state="UNCERTAINTY_REJECT")
    if (tuple(k for k,_ in bases)!=("A","B","C") or
        tuple(k for k,_ in points)!=("P","Q","R","S")):
        return dict(state="INVENTORY_REJECT")
    ev={}
    for k,(bx,by) in bases:
        per={q:point_margin(F(px-bx),F(py-by),e) for q,(px,py) in points}
        lo=min(v[2] for v in per.values())
        hi=min(v[3] for v in per.values())
        ev[k]=(lo,hi)
    cert=[k for k,(a,b) in ev.items() if a>=0]
    excluded=[k for k,(a,b) in ev.items() if b<0]
    unknown=[k for k,(a,b) in ev.items() if a<0<=b]
    dominance=[[a,b] for a in cert for b in cert if ev[a][0]>ev[b][1]]
    not_orderable=[[a,b] for i,a in enumerate(cert) for b in cert[i+1:]
                   if [a,b] not in dominance and [b,a] not in dominance]
    return dict(state="PAPER_SCREEN",bounds={k:list(map(str,v)) for k,v in ev.items()},
                covered=cert,excluded=excluded,coverage_unknown=unknown,
                strict_dominance=dominance,not_orderable=not_orderable)


def report():
    per={}
    for k,(x,y) in BASES:
        per[k]={q:list(map(str,point_margin(F(px-x),F(py-y),F(1,4))))
                for q,(px,py) in POINTS}
    return dict(contract="ARM006-paper-v1",hardware="NOT_RUN",
                column_order=["r2_lo","r2_hi","margin_lo","margin_hi","margin_nominal"],
                detailed=per,cases={
                  "usual_box":compare(BASES,POINTS,FRAME,F(1,4)),
                  "nominal":compare(BASES,POINTS,FRAME,F(0)),
                  "larger_box":compare(BASES,POINTS,FRAME,F(3,4)),
                  "straddles_inner":compare(BASES,POINTS,FRAME,F(5,4)),
                  "wrong_frame":compare(BASES,POINTS,"paper-camera-v1",F(1,4)),
                  "missing_point":compare(BASES,POINTS[:-1],FRAME,F(1,4)),
                  "duplicate_point":compare(BASES,(POINTS[0],POINTS[0],*POINTS[2:]),FRAME,F(1,4)),
                  "bad_uncertainty":compare(BASES,POINTS,FRAME,F(-1,4)),
                })


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
