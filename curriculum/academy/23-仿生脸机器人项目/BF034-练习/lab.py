"""Imaginary interval certificates. No hardware, coordinates, or control endpoints."""
import argparse
import csv
from pathlib import Path

KINDS=("structure","skin","controller")
FIX = {
 "offset":((-8,9),(-4,7),(-6,5),"current"),
 "touch":((-3,2),(2,4),(0,3),"current"),
 "empty":((-3,0),(1,4),(0,3),"current"),
 "unknown":((-8,9),None,(-6,5),"current"),
 "stale":((-8,9),(-4,7),(-6,5),"old-skin"),
 "wrong-axis":((-8,9),(-4,7),(-6,5),"other-axis"),
 "bad-bound":((-8,9),(7,-4),(-6,5),"current"),
 "tie":((-4,5),(-4,7),(-6,5),"current"),
 "negative-only":((-9,-2),(-8,-1),(-6,3),"current"),
 "lattice-empty":((1,1),(1,4),(0,5),"current"),
 "zero-only":((-1,0),(0,1),(0,4),"current"),
}

def solve(windows,scope):
    if scope!="current":
        return "unqualified",None,None,"","",()
    if any(w is None for w in windows):
        return "unknown",None,None,"","",()
    if any(a>b for a,b in windows):
        return "invalid-bound",None,None,"","",()
    lo=max(a for a,b in windows)
    hi=min(b for a,b in windows)
    lows="+".join(n for n,(a,b) in zip(KINDS,windows) if a==lo)
    highs="+".join(n for n,(a,b) in zip(KINDS,windows) if b==hi)
    if lo>hi:
        return "empty",lo,hi,lows,highs,()
    lattice=tuple(x for x in range(lo+(lo%2),hi+1,2))
    return ("closed" if lattice else "no-grid"),lo,hi,lows,highs,lattice

def export(d):
    d.mkdir(exist_ok=False)
    rows=[]; results=[]
    for name,(*ww,scope) in FIX.items():
        rows.extend((name,n,scope,* (w if w is not None else ("",""))) for n,w in zip(KINDS,ww))
        status,lo,hi,ll,hh,grid=solve(ww,scope)
        results.append((name,status,lo,hi,ll,hh,";".join(map(str,grid)),0))
    for file,header,data in (
      ("bounds",("case","source","scope","low","high"),rows),
      ("intersection",("case","state","low","high","low_sources","high_sources","grid","effects"),results),
    ):
        with (d/(file+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(data)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF034: eleven synthetic cards; no output or hardware endpoints.")
