from fractions import Fraction as F
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def normal(x,g,k):
    return k*max(F(0),x-g)


def step(force,lever):
    effort=lever*force
    heat=effort*effort/9
    return effort,heat


def run(xs,g,k,lever,carry,initial):
    t=initial
    seq=[]
    for x in xs:
        f=normal(x,g,k)
        effort,q=step(f,lever)
        t=carry*t+q
        seq.append((f,effort,q,t))
    return seq


def grid():
    for xs,g,k,lev,c,ini in product(product(range(4),repeat=3),range(3),(F(1),F(2)),
                    (F(1,2),F(3,2)),(F(0),F(1,2),F(3,4)),(F(0),F(1))):
        for row in run(xs,F(g),k,lev,c,ini):
            yield row


def main():
    out=Path(sys.argv[1]);out.mkdir()
    xs=(0,1,2,3,4)
    scene=run(xs,F(1),F(2),F(3,2),F(1,2),F(0))
    reverse=run(xs[::-1],F(1),F(2),F(3,2),F(1,2),F(0))
    members=list(grid())
    render=lambda v:list(map(str,v))
    idx={"R":"expected","S":"challenge","U":"unknown","X":"excluded_identity"}
    result=dict(schema="Z081-paper-v1",design={"normal":[0,1,2,3],"challenge":[4],"gap":"1",
        "slope":"2","lever":"3/2","retention":"1/2","initial":"0","bound":"5"},
        table=[render(r) for r in scene],thermal_cap=["pass" if r[3]<=5 else "fail" for r in scene],
        full_reverse=render(r[3] for r in reverse),roles=idx,
        synthetic_missing_input=["0","0",None,None,None],
        shifted=render(normal(x,F(1,2),F(2)) for x in xs),
        unknown=["physical_contact","real_thermal_margin"],
        grid_rows=len(members),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in members).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
