from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def independent():
    for m,v,t,p,q,z in product(range(1,5),range(1,5),range(1,5),range(3),range(3),(Q(1),Q(3,2))):
        a=(m,v,m+p,v+q); b=(m,v,m+q,v+p)
        changes=tuple(int(d2>z*d1)-int(d2<z*d1) for d1,d2 in zip(a,b))
        yield (*(Q(t,d) for d in a),*(Q(t,d)*z for d in b),*changes)


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,r)) for r in independent()]
    expect=dict(schema="Z082-paper-v1",densities=[["2","8/3","1","4/3"],["9/5","9/2","3/2","9/5"]],
      bounds=[["30/17","34/15"],["34/21","2"]],envelopes=[["3","2","1"],["5/2","2","1"]],
      fits_length=[False,True],ratios=["2","3"],ideal_torque=["4","6"],ideal_speed=["3","2"],
      equal_power=["12","12"],rms_squared=["36","9"],unknown=["rated_real_output","fabrication","measured_thermal_limit"],
      grid_count=len(rows),grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=expect:raise SystemExit("independent check mismatch")
    print("PASS",len(rows),"cross-product ordering and independent tied-density review")


if __name__=="__main__":
    main()
