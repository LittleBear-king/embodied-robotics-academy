from fractions import Fraction as Q
from itertools import product
from hashlib import sha256
from pathlib import Path
import json
import sys


def alternate():
    for a,b,l,o in product(range(1,9),range(1,9),(Q(1,3),Q(1),Q(2)),range(-3,4)):
        m=a+b;h=(b-a)*l;i=m*l*l
        yield m,h,i,h/m,4*a*b*l*l/m,4*a*b*l*l,i-2*o*h+m*o*o


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,r)) for r in alternate()]
    expected=dict(schema="Z073-paper-v1",cohorts=[["4","2","4","1/2","3","12"],["6","8","24","4/3","40/3","80"]],
       box=[8,2],invalid=[["4","8","4","-48"],["6","8","4","-40"]],
       covariance=[["1","4","0"],["0","2","2"],["-1","0","4"]],
       second_moments=["5/4","5/4","-1/4"],rejected_mix_before="1/2",rejected_mix_after="1/5",
       unknown=["true_prior","unseen_batches"],grid_count=len(rows),
       grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=expected:
        raise SystemExit("independent report mismatch")
    print("PASS",len(rows),"parallel-axis and centered second-moment derivation")


if __name__=="__main__":
    main()
