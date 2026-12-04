"""Synthetic grid and symbolic coupled constraints, never commands."""
import argparse
import csv
from pathlib import Path

DOM=range(-3,4)
MODES=("box","coupled","hole","missing","old")

def status(mode,x,y):
    if not (x in DOM and y in DOM):
        return "outside-domain","domain"
    if mode=="old":
        return "unknown","old-version"
    if mode=="box":
        return "feasible","box-only"
    if mode=="missing":
        return "unknown","missing-coupling"
    if abs(x)+abs(y)>4:
        return "forbidden","shared-budget"
    if mode=="hole" and abs(x)<=1 and abs(y)<=1:
        return "forbidden","internal-hole"
    return "feasible","all-paper-gates"

def export(d):
    d.mkdir(exist_ok=False)
    for name,header,rows in (
      ("grid",("mode","x","y","state","reason","effects"),
       ((mode,x,y,*status(mode,x,y),0) for mode in MODES for y in reversed(DOM) for x in DOM)),
      ("forbidden",("mode","x","y","reason"),
       ((mode,x,y,why) for mode in MODES for y in reversed(DOM) for x in DOM
        for s,why in [status(mode,x,y)] if s=="forbidden")),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)
    sym={"forbidden":"X","feasible":".","unknown":"?"}
    lines=[]
    for mode in MODES:
        lines.append(mode)
        for y in reversed(DOM):
            lines.append(f"{y:+}: "+"".join(sym[status(mode,x,y)[0]] for x in DOM))
    (d/"map.txt").write_text("\n".join(lines)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF038: 245 proposed symbolic points, never physical motion.")
