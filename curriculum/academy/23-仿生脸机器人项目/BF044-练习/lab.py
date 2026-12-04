"""Fictional orthographic witnesses; no cameras, hardware, or external media."""
import argparse
import csv
from pathlib import Path

# Front pair is image x. Side values point toward the paper front in mm.
# Depth pair describes distance away from a virtual camera in mm.
CARDS = {
 "front-A": (10,14,None,None,None,None,"front-only"),
 "front-B": (10,14,None,None,None,None,"front-only"),
 "side-A": (10,14,7,11,None,None,"current"),
 "side-B": (10,14,7,15,None,None,"current"),
 "depth-A": (10,14,None,None,60,56,"current"),
 "depth-B": (10,14,None,None,60,52,"current"),
 "rigid-shift": (10,14,17,21,50,46,"current"),
 "bad-pair": (10,14,7,15,None,None,"wrong-identity"),
 "asynchronous": (10,14,7,15,None,None,"wrong-tick"),
 "side-occluded": (10,14,7,None,None,None,"current"),
 "invalid-depth": (10,14,None,None,60,0,"current"),
 "both-agree": (10,14,7,15,60,52,"current"),
 "both-conflict": (10,14,7,15,60,56,"current"),
 "wrong-scale": (10,14,7,15,None,None,"bad-scale"),
 "measured-zero": (10,14,7,7,60,60,"current"),
}
def verdict(row):
    _,_,sa,sb,da,db,state=row
    if state!="current":
        return state,None,None,None
    side=sb-sa if sa is not None and sb is not None else None
    depth=da-db if da is not None and db is not None and da>0 and db>0 else None
    if side is not None and depth is not None and side!=depth:
        return "conflict",side,depth,None
    if side is not None:
        return "paired" if depth is not None else "side-only",side,depth,side
    if depth is not None:
        return "depth-only",None,depth,depth
    return "no-valid-depth",None,None,None

def export(d):
    d.mkdir(exist_ok=False)
    for name,h,r in (
        ("witness",("case","front_anchor_x","front_target_x","side_anchor_mm","side_target_mm",
                    "range_anchor_mm","range_target_mm","scope"),((k,*v) for k,v in CARDS.items())),
        ("result",("case","state","side_mm","depth_mm","protrusion_mm","effects"),
         ((k,*verdict(v),0) for k,v in CARDS.items())),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n"); w.writerow(h); w.writerows(r)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF044: 15 purely fictional cases; no video, sensor or subject.")
