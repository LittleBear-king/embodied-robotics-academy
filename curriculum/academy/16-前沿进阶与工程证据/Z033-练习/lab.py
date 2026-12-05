"""Z033 exact paper event cards. Not a simulation of actual assets."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def wall(g0,v,h,restitution,reason="eligible"):
    row=dict(reason=reason,endpoints=None,hit=None,post_speed=None,split_endpoint=None)
    if reason!="eligible":
        return row
    g0,v,h,e=map(F,(g0,v,h,restitution))
    end=g0+h*v
    row["endpoints"]=[str(g0),str(end)]
    if g0<0:
        row["reason"]="initial_overlap"
    elif v>=0:
        row["reason"]="not_approaching"
    elif end>0:
        row["reason"]="no_hit_this_step"
    else:
        t=-g0/v
        vp=-e*v
        row.update(hit=str(t),post_speed=str(vp),split_endpoint=str(vp*(h-t)))
    return row


def slab(x0,x1,lo,hi):
    dx=F(x1)-F(x0)
    if dx==0:
        return None
    labs=sorted([(F(lo)-x0)/dx,(F(hi)-x0)/dx])
    left,right=max(F(0),labs[0]),min(F(1),labs[1])
    return None if left>right else [str(left),str(right)]


def order(x,y):
    return "a_first" if x[1]<y[0] else "b_first" if y[1]<x[0] else "unresolved"


def run():
    cards=dict(wall=wall(2,-3,1,F(1,2)),right_edge=wall(2,-2,1,F(1,2)),
               separating=wall(0,2,1,F(1,2)),empty=wall(2,-1,1,F(1,2)),
               overlap=wall(-1,2,1,F(1,2)),
               wrong_pair=wall(2,-3,1,F(1,2),"unbound_geometry"),unspecified_path=wall(2,-3,1,F(1,2),"path_unqualified"))
    events=dict(shallow={"endpoint_gap":["3/16","3/16"],"zero_times":["1/4","3/4"],"role":"hidden_overlap"},
                tangent={"endpoint_gap":["1/4","1/4"],"zero_times":["1/2"],"role":"touch_without_crossing"})
    return dict(rows=cards,slab=dict(forward=slab(0,3,1,2),reverse=slab(3,0,1,2),miss=slab(0,1,2,3)),
                polynomial=events,order=dict(disjoint=order((1,2),(3,4)),touch=order((1,2),(2,4)),overlap=order((1,3),(2,4))))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    output=p.parse_args().new_dir
    output.mkdir()
    (output/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
