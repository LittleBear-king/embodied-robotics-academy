"""Fictional planar markers and signs only, not real motion or calibration."""
import argparse
import csv
from pathlib import Path

# handedness of view, negative/zero/positive projected coordinate, anchor status
CASES = {
    "normal": (1,(28,30,32),"agreed"),
    "mirrored": (-1,(72,70,68),"agreed"),
    "reverse-mount": (1,(32,30,28),"agreed"),
    "reverse-mirror": (-1,(68,70,72),"agreed"),
    "no-reference": (None,(72,70,68),"missing"),
    "wrong-reference": (-1,(72,70,68),"mismatch"),
    "occluded": (1,(None,30,32),"agreed"),
    "no-center": (1,(28,None,32),"agreed"),
    "deadband": (1,(30,30,31),"agreed"),
    "same-side": (1,(31,30,32),"agreed"),
    "edge": (1,(29,30,31),"agreed"),
    "degenerate": (0,(28,30,32),"agreed"),
}

def anchors(s):
    return (None,None) if s is None else ((10,90) if s==1 else ((90,10) if s==-1 else (50,50)))

def judge(ref_left,ref_right,points,scope):
    if scope!="agreed" or ref_left is None or ref_right is None:
        return ("unqualified-reference",None,None,None)
    if ref_left==ref_right:
        return ("degenerate-reference",None,None,None)
    sign=1 if ref_right>ref_left else -1
    if any(v is None for v in points):
        return ("missing-observation",sign,None,None)
    lo,z,hi=points
    nd,pd=sign*(lo-z),sign*(hi-z)
    if not nd or not pd:
        return ("unresolved-zero",sign,nd,pd)
    if (nd>0)==(pd>0):
        return ("same-side",sign,nd,pd)
    return ("positive" if pd>0 else "negative",sign,nd,pd)

def export(out):
    out.mkdir(exist_ok=False)
    raw=[(case,*anchors(s),*pts,scope) for case,(s,pts,scope) in CASES.items()]
    proof=[(case,*judge(a,b,(neg,z,pos),scope),0) for case,a,b,neg,z,pos,scope in raw]
    for name,h,r in (
        ("markers",("case","left","right","negative","zero","positive","scope"),raw),
        ("signs",("case","status","view_sign","negative_delta","positive_delta","effects"),proof),
    ):
        with (out/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n"); w.writerow(h); w.writerows(r)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF032: 12 synthetic marker cases, no real motion.")
