from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def alternate():
    for a,b,branch,k,u,v,fx,fy in product(range(1,5),range(5),(-1,1),(Q(0),Q(1,2),Q(1)),(-1,0,1),(-1,0,1),(-1,1),(-1,1)):
        y=branch*b
        p=((1+k)*a,(1+k)*y)
        det=2*a*y
        if not y:
            yield (*p,0,*([None]*7))
            continue
        # Difference/sum of scalar equations, no cross-product solve.
        xx=(Q(u)+Q(y*v,a))/2
        yy=Q(a,y)*xx
        px=(1+k)*xx-k*u
        py=(1+k)*yy-k*v
        virtual=(1+k)*(fx*xx+fy*yy)-k*(fx*u+fy*v)
        yield (*p,det,xx,yy,px,py,virtual,0,0)


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    lines=[';'.join(map(str,row)) for row in alternate()]
    expected=dict(schema="Z070-paper-v1",
       upper=["13/2","6","24","4/3","1","2","1/2","5/2","0","0"],
       lower=["13/2","-6","-24","-4/3","1","-2","1/2","-11/2","0","0"],
       count=len(lines),digest=sha256(("\n".join(lines)+"\n").encode()).hexdigest(),
       crank_gap_squared=["36","244/5","100"],reach_labels=["two","two","touch"],
       midpoint_algebra=["-16","-16"],line_clearance="2",lower_clearance="-10",
       potential_change="12",kinetic_change="17/4",missing=["contact","observed_path"])
    if expected!=got: raise SystemExit("result mismatch")
    print("PASS",len(lines),"independent terms / fixed hand branches")


if __name__=="__main__":
    main()
