from fractions import Fraction as F
from pathlib import Path
from itertools import product
from hashlib import sha256
import json
import sys


def classify(center,u,lo,hi):
    a,b=center-u,center+u
    if a>=lo and b<=hi: return "pass"
    if b<lo or a>hi: return "fail"
    return "unknown"


def reach(mask):
    edges=((0,1),(0,2),(1,3),(2,3))
    seen={0}
    for i,(a,b) in enumerate(edges):
        if mask & (1<<i) and a in seen:
            seen.add(b)
    return 3 in seen


def grid():
    for h,j,u,k,mask in product(range(-2,3),range(-2,3),(F(0),F(1,8),F(1,4)),
                                 (F(1,8),F(1,4)),range(16)):
        measured=F(1,2)+F(h-j,8)
        low,high=F(1,2)-k,F(1,2)+k
        yield measured,measured-u,measured+u,classify(measured,u,low,high),int(reach(mask))


def main():
    d=Path(sys.argv[1]);d.mkdir()
    g=F(1,2)
    w=F(1,4)
    a=g-2*w; b=g+2*w
    rows=list(grid())
    render=lambda s:list(map(str,s))
    res=dict(schema="Z083-paper-v1",nominal="1/2",independent=render((a,b)),common=render((g,g)),
        lower_hard=render((F(1,4),F(3,4))),counts=[7,9],
        inspected=[classify(x,F(1,8),F(1,4),F(3,4)) for x in (F(1,2),F(1,4),F(1))],
        path=[reach(5),reach(3),reach(10)],hypothetical_cp="1",hypothetical_cpk="1/2",
        unknown=["real_process_capability","actual_fit","fabrication_status"],
        grid_count=len(rows),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest())
    (d/"report.json").write_text(json.dumps(res,sort_keys=True,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
