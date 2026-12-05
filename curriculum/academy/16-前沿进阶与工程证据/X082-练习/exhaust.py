"""Small, bounded differential sweep plus a closed-form third predicate."""
from itertools import permutations, product
from pathlib import Path
import json
from runpy import run_path

root=Path(__file__).parent
a=run_path(str(root/"sweep.py"))["solve"]
b=run_path(str(root/"cells.py"))["solve"]
def equal(x,y,w):
    if x!=y:
        raise SystemExit(f"{w}: {x!r} != {y!r}")

n=4
intervals=[(l,h) for l in range(n+1) for h in range(l,n+1)]
overlap=0
for (p,q),(r,s) in product(intervals,repeat=2):
    rows=[["a","L",p,q],["b","R",r,s]]
    x,y=a(n,rows),b(n,rows)
    equal(x,y,rows)
    left=q-p; right=s-r
    both=max(0,min(q,s)-max(p,r))
    overlap+=bool(both)
    expected=(left,right,both,left+right-both,n-left-right+both,left+right,
              2 if both else 1 if left+right else 0)
    fields=("left_union","right_union","intersection","union","blank","record_cells","peak_records")
    equal(tuple(x[k] for k in fields),expected,rows)
equal(overlap,70,"triangular count")
fixture=json.loads((root/"fixtures.json").read_text())
rows=fixture["cases"]["overlap"]
for solve in (a,b):
    ref=solve(8,rows)
    for order in permutations(rows):
        equal(solve(8,order),ref,"permutation")
    split=[["a-left","L",0,2],["a-right","L",2,4],*rows[1:]]
    equal(solve(8,split),ref,"adjacent splitting")
    mirrored=[[pid,"L" if side=="R" else "R",8-h,8-l] for pid,side,l,h in rows]
    x=solve(8,mirrored)
    equal((x["left_union"],x["right_union"],x["intersection_ranges"],x["peak_ranges"]),
          (4,6,[[2,5]],[[4,5]]),"mirror and swap")
print("225 exact pairs; 70 positive overlaps; permutation, split and reflection checked")
