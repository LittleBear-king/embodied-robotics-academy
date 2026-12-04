"""Fictional pulses and unitless voltage marks. No electronics/measurement I/O."""
import argparse
import csv
from fractions import Fraction as F
from pathlib import Path

PULSES = {"aligned": (2,2,2), "staggered": (2,5,8)}
N = 12

def raw(offsets):
    for t in range(N):
        i = sum(2 for start in offsets if start <= t < start+2)
        p = 24-i
        yield t,i,p,p-i

def observations(rows, view):
    if view == "source-fast":
        return [F(row[2]) for row in rows]
    if view in ("local-fast", "local-no-basis"):
        return [F(row[3]) for row in rows]
    if view == "local-point-3":
        return [F(rows[i][3]) for i in range(0,N,3)]
    if view == "local-point-3-shift":
        return [F(rows[i][3]) for i in range(1,N,3)]
    if view == "local-mean-3":
        return [sum((F(row[3]) for row in rows[i:i+3]), F(0))/3 for i in range(0,N,3)]
    if view == "local-gap":
        return []
    raise ValueError("view")

VIEWS=("source-fast","local-fast","local-point-3","local-point-3-shift","local-mean-3","local-gap","local-no-basis")

def rules(view, values):
    if not values:
        return "", "", "", "missing-window"
    floor=min(values)
    if view == "local-no-basis":
        return str(floor), "", str(floor-16), "missing-baseline"
    scope={"local-fast":"full-toy-local","source-fast":"full-toy-source"}.get(view,"observed-only")
    return str(floor),str(24-floor),str(floor-16),scope

def export(path):
    path.mkdir(exist_ok=False)
    traces={name:list(raw(offsets)) for name,offsets in PULSES.items()}
    for file,head,rows in (
        ("trace.csv",("scenario","tick","current_marks","source_marks","local_marks"),
         ((name,*row) for name,series in traces.items() for row in series)),
        ("views.csv",("scenario","view","values","min_seen","drop_seen","margin_seen","scope"),
         ((name,view,";".join(map(str,values)),*rules(view,values))
          for name,series in traces.items() for view in VIEWS for values in [observations(series,view)])),
    ):
        with (path/file).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n"); w.writerow(head); w.writerows(rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF028: 24 synthetic cells, 14 views, no actual instrument or hardware.")
