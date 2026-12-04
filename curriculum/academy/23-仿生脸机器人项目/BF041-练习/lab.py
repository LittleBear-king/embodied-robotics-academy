"""Fictional planar projection; never opens a camera or reads external media."""
import argparse
import csv
from fractions import Fraction as Q
from pathlib import Path

CASES={
 "base":(0,1,1,0,"yes","current"),
 "head-shift":(3,1,1,0,"yes","current"),
 "zoom-only":(0,2,1,0,"yes","current"),
 "zoom-head":(3,2,1,0,"yes","current"),
 "exposure-only":(0,1,2,0,"yes","current"),
 "camera-offset":(0,1,1,3,"yes","current"),
 "lost-scale":(3,1,1,0,"no","current"),
 "clipped-contrast":(3,1,3,0,"yes","current"),
 "wrong-plane":(3,1,1,0,"yes","other-plane"),
 "missing-fixed-anchor":(3,1,1,0,"yes","no-anchor"),
}

def project(t,z,e,c,present,identity):
    px=lambda x:z*x+c
    left=px(-2) if present=="yes" else None
    right=px(2) if present=="yes" else None
    anchor=px(0) if identity!="no-anchor" else None
    point=px(1+t)
    black=min(12,4*e)
    white=min(12,8*e)
    return left,right,anchor,point,black,white

def assess(raw,scope):
    left,right,anchor,point,black,white=raw
    if left is None or right is None:
        return "missing-scale",None,None
    if scope=="other-plane":
        return "inapplicable-plane",None,None
    if right<=left:
        return "invalid-scale",None,None
    scale=Q(right-left,4)
    if anchor is None:
        return "missing-fixed-anchor",scale,None
    if white-black<2:
        return "contrast-unresolved",scale,None
    return "paper-only",scale,Q(point-anchor)/scale-1

def export(d):
    d.mkdir(exist_ok=False)
    raw=[]; verdict=[]
    for name,args in CASES.items():
        r=project(*args)
        raw.append((name,*r,args[-1]))
        verdict.append((name,*assess(r,args[-1]),0))
    for name,header,rows in (
      ("markers",("case","scale_left","scale_right","fixed","head","dark","bright","scope"),raw),
      ("decisions",("case","state","scale","relative_shift","effects"),verdict),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF041: ten fictional cards, no cameras, media or live measurements.")
