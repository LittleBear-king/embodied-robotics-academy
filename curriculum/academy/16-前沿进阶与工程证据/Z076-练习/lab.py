from fractions import Fraction as F
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys

DIR=((F(1),F(0)),(F(0),F(1)),(F(3,5),F(4,5)))


def moments(points,o=(0,0)):
    ans=[F(0)]*4
    for x,y,m in points:
        x-=o[0]; y-=o[1]
        for i,v in enumerate((y*y,x*x,-x*y,x*x+y*y)):
            ans[i]+=m*v
    return tuple(ans)


def pair(w,r,d):
    x,y=(r*z for z in d)
    return ((-x,-y,F(w)),(x,y,F(w)))


def scalar(w,r,d,o,v,t):
    points=pair(w,r,d)
    xx,yy,xy,j=moments(points)
    shifted=moments(points,(0,o))[3]
    return xx,yy,xy,j,shifted,t/j,j*v*v/2,t*t/(2*j)


def grid():
    for w,r,d,o,v,t in product(range(1,5),range(1,4),DIR,(-2,0,2),range(-2,3),(1,12)):
        yield scalar(w,r,d,o,v,t)


def main():
    out=Path(sys.argv[1]);out.mkdir()
    seq=list(grid())
    a=scalar(2,1,DIR[0],2,2,12)
    b=scalar(2,3,DIR[0],2,2,12)
    tilted=moments(pair(2,1,DIR[2]))
    render=lambda u:list(map(str,u))
    res=dict(schema="Z076-paper-v1",mass=["4","4"],center=[["0","0"],["0","0"]],
           compact=render(a),spread=render(b),tilted=render(tilted),
           L_for_omega_x=render((tilted[0],tilted[2])),translation_energy="8",
           held_static_torque="0",inference=["no_unique_distribution","real_device_not_measured"],
           grid_count=len(seq),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in seq).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(res,sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
