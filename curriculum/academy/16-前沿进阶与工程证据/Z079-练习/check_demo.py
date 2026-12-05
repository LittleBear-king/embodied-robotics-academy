from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def alternate():
    for x,v,a,h,n,b in product(range(-2,3),range(-2,3),range(-2,3),(Q(1,2),Q(1)),range(1,5),(-1,0,1)):
        t=n*h
        dx=v*t+a*t*t/2
        xb=x+dx+b*t*t/2; vb=v+(a+b)*t
        first=x+v*t+a*h*h*Q(n*(n-1),2)
        last=x+v*t+a*h*h*Q(n*(n+1),2)
        yield x+dx,v+a*t,xb,vb,xb,vb,first,last,b*(2*v*t+(a+b)*t*t)


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,r)) for r in alternate()]
    expect=dict(schema="Z079-paper-v1",reference=["1","-2"],common_a=["3","0"],common_b=["3","0"],
      common_delta=["0","0"],reference_delta=["2","2"],explicit=["2","-2"],semi_implicit=["0","-2"],
      fine=["3/2","-2"],masquerade_final=["1","0"],masquerade_early=["1/2","2"],
      invariant_biased=["0","4"],unknown=["real_validation","shared_sources_not_checked_elsewhere"],
      grid_count=len(rows),grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=expect: raise SystemExit("independent check mismatch")
    print("PASS",len(rows),"closed-form and expanded invariant reference")


if __name__=="__main__":
    main()
