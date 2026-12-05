"""Exact fictional load evidence at a defined reporting axis; no real inputs."""
import argparse
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

Z=Q(0)
def v(*arg): return tuple(map(Q,arg))
BASE=dict(force=v(0,-20,0),point=v("3/10","1/10",0),moment=v(0,0,0),
          report=v(0,0,0),axis=v(0,0,1),estimate=Q(-23,4),
          origin_id="world_O",available=True,paired=True,independent=True,
          acting="environment_on_model",frame="paper_world")
CARDS=(
 ("direct_reference",{}),
 ("with_free_couple",{"moment":v(0,0,1)}),
 ("move_report_point",{"report":v("1/10",0,0),"origin_id":"parallel_P"}),
 ("tilted_axis",{"point":v(2,3,0),"force":v(3,-4,0),"axis":v("3/5",0,"4/5"),"estimate":Q(-27,2)}),
 ("reaction_reversed",{"force":v(0,20,0),"acting":"model_on_environment"}),
 ("different_frame",{"frame":"paper_local"}),
 ("reference_from_estimate",{"independent":False}),
 ("wrong_snapshot",{"paired":False}),
 ("missing_reference",{"available":False}),
 ("axis_not_normalized",{"axis":v(0,0,2)}),
)

def cross(a,b):
    x,y,z=a; u,w,v_=b
    return y*v_-z*w,z*u-x*v_,x*w-y*u
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def ts(a): return [str(x) for x in a]

def card(name,r):
    result=None
    if not r["available"]: status="reference_missing"
    elif not r["independent"]: status="common_evidence_path"
    elif not r["paired"]: status="time_unpaired"
    elif r["frame"]!="paper_world": status="frame_not_aligned"
    elif r["acting"]!="environment_on_model": status="actor_not_aligned"
    elif dot(r["axis"],r["axis"])!=1: status="axis_not_unit"
    else:
        m=add(cross(sub(r["point"],r["report"]),r["force"]),r["moment"])
        scalar=dot(m,r["axis"])
        status="comparable" if r["origin_id"]=="world_O" else "reference_only_other_axis_line"
        result=dict(moment=ts(m),projected=str(scalar),
               estimate_minus_reference=str(r["estimate"]-scalar) if status=="comparable" else None)
    return dict(id=name,status=status,values=result)

def uncertainty():
    vals=[x*y for x,y in product((Q(29,100),Q(31,100)),(-21,-19))]
    L,U=min(vals),max(vals)
    e=Q(-23,4)
    R=e-U,e-L
    return dict(reference=ts((L,U)),residual=ts(R),estimate_consistent=R[0]<=0<=R[1],
                all_within_half=max(abs(q) for q in R)<=Q(1,2))

def build():
    return dict(schema="Z016-paper-independent-load-v1",units="m N N m",
                results=[card(n,BASE|ed) for n,ed in CARDS],uncertainty=uncertainty())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    out=p.parse_args().new_dir; out.mkdir()
    (out/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")
if __name__=="__main__":
    main()

