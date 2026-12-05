from pathlib import Path
from itertools import permutations,product
from hashlib import sha256
import json
import sys


def window(ready,cover,start,end):
    if start>end: raise ValueError("descending acquisition")
    a,b=ready; c,d=cover
    if b>=c: raise ValueError("hypotheses can cross")
    if b<=start and end<c: return "valid"
    if start<a or end>=d: return "invalid"
    return "unknown"


def orders(seq):
    pos={x:i for i,x in enumerate(seq)}
    structural=pos["R"]<pos["A"]<pos["C"]
    observed=structural and pos["A"]<pos["M"]<pos["C"]
    return structural,observed


def grid():
    for a,u,d,v,s,r in product(range(3),range(3),range(3),range(3),range(9),range(4)):
        close=a+u+1+d
        args=((a,a+u),(close,close+v),s,s+r)
        yield (*args[0],*args[1],s,s+r,window(*args))


def main():
    out=Path(sys.argv[1]);out.mkdir()
    topo=["".join(s) for s in permutations("RACM") if orders(s)[0]]
    qual=["".join(s) for s in permutations("RACM") if orders(s)[1]]
    ranges=[(4,7),(3,7),(1,2),(7,8),(7,9),(8,8)]
    rows=list(grid())
    result=dict(schema="Z084-paper-v1",permutations=24,structure=sorted(topo),qualified=sorted(qual),
        acquisition=[window((3,4),(8,9),s,e) for s,e in ranges],
        guaranteed=["4","8","left_closed_right_open"],possible=["3","9","left_closed_right_open"],
        epochs=["epoch1:4:unique","epoch2:4:distinct"],missing=["actual_device_data","real_assembly_validation"],
        grid_count=len(rows),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
