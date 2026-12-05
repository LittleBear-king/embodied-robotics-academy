from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def alternate():
    for a,ui,init in product((Q(-1,2),Q(0),Q(1,2),Q(3,4)),product(range(-1,2),repeat=5),range(-1,2)):
        y=tuple(a**n*init+sum((1-a)*a**(n-1-j)*u for j,u in enumerate(ui[:n])) for n in range(1,6))
        z=tuple(u-v for u,v in zip(ui,y))
        ordered=sorted(map(abs,z))
        yield (*y,*z,ordered[-1],sum(ordered,Q(0))/5)


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    seq=[";".join(map(str,r)) for r in alternate()]
    expect=dict(schema="Z077-paper-v1",step=[["1/2","3/4","7/8","15/16","31/32"],["1/4","7/16","37/64","175/256","781/1024"]],
      threshold=[2,5],dc=["1","1","1"],rotating=["1","5/4","1","15/16","1"],
      ramp=[["1","3/2","7/4","15/8","31/16"],["1","7/4","37/16","175/64","781/256"]],
      alt_ampl=["1/3","1/7"],window=[["3/4","3/4"],["21/16","7/16"]],
      unseen=["energy","real_dynamics"],grid_count=len(seq),
      grid_digest=sha256(("\n".join(seq)+"\n").encode()).hexdigest())
    if got!=expect:
        raise SystemExit("independent check mismatch")
    print("PASS",len(seq),"expanded convolution and fixed paper trajectories")


if __name__=="__main__":
    main()
