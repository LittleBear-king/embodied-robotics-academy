"""Paper-only orthographic projections; no devices or externally supplied images."""
import argparse
import csv
from fractions import Fraction as F
from pathlib import Path

# shift, yaw cosine/sine, physical displacement x/z, anchor slip, evidence status
CASES={
 "base":(0,F(1),F(0),0,0,0,"frontal"),
 "slide":(4,F(1),F(0),0,0,0,"frontal"),
 "local-move":(0,F(1),F(0),2,0,0,"frontal"),
 "slide-local":(4,F(1),F(0),2,0,0,"frontal"),
 "yaw-static":(0,F(3,5),F(4,5),0,0,0,"rotated"),
 "yaw-hidden":(0,F(3,5),F(4,5),2,1,0,"rotated"),
 "yaw-unknown":(0,F(3,5),F(4,5),2,1,0,"pose-unknown"),
 "anchor-slip":(0,F(1),F(0),0,0,2,"wrong-anchor"),
 "lost-anchor":(4,F(1),F(0),2,0,0,"no-anchor"),
 "lost-target":(4,F(1),F(0),2,0,0,"no-target"),
}

def project(shift,c,s,dx,dz,slip,tag):
    anchor=F(shift)+c*slip
    marker=F(shift)+c*(3+dx)+s*dz
    return (None if tag=="no-anchor" else anchor,
            None if tag=="no-target" else marker)

def judge(a,m,tag):
    if a is None or m is None:
        return None,None,"missing"
    delta=m-a-3
    if tag=="frontal":
        return delta,delta,"paper-horizontal"
    return delta,None,tag

def export(d):
    d.mkdir(exist_ok=False)
    sources=[]; verdicts=[]
    for name,args in CASES.items():
        raw=project(*args)
        sources.append((name,*raw,args[-1]))
        verdicts.append((name,*judge(*raw,args[-1]),0))
    for name,h,rows in (
        ("projection",("case","anchor_x","target_x","certificate"),sources),
        ("assessment",("case","projected_delta","qualified_horizontal","state","effects"),verdicts),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(h);w.writerows(rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF042: 10 synthetic planar evidence cards, no device or media.")
