from fractions import Fraction as F
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def traj(a,u,x=F(0)):
    out=[]
    for v in u:
        x=a*x+(1-a)*v
        out.append(x)
    return tuple(out)


def rotate():
    z,w=F(-1),F(0)
    out=[]
    for _ in range(5):
        z,w=-w/2,z/2
        out.append(1+z)
    return out


def grid():
    for a,ui,init in product((F(-1,2),F(0),F(1,2),F(3,4)),product(range(-1,2),repeat=5),range(-1,2)):
        y=traj(a,ui,F(init))
        mismatch=tuple(ui[i]-y[i] for i in range(5))
        yield y+mismatch+(max(map(abs,mismatch)),sum(map(abs,mismatch))/5)


def main():
    out=Path(sys.argv[1]);out.mkdir()
    a,b=F(1,2),F(3,4)
    starts=[traj(d,(1,)*5) for d in (a,b)]
    y=[traj(d,range(5)) for d in (a,b)]
    render=lambda s:list(map(str,s))
    rows=list(grid())
    data=dict(schema="Z077-paper-v1",step=[render(s) for s in starts],
        threshold=[next(i+1 for i,x in enumerate(s) if x>=F(3,4)) for s in starts],
        dc=["1","1","1"],rotating=render(rotate()),
        ramp=[render(i+1-x for i,x in enumerate(t)) for t in y],
        alt_ampl=render((1-d)/(1+d) for d in (a,b)),
        window=[[str(sum(1-x for x in s[:2])),str(max(s[:2]))] for s in starts],
        unseen=["energy","real_dynamics"],grid_count=len(rows),
        grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
