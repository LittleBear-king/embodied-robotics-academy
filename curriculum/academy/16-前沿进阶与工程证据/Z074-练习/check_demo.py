from fractions import Fraction as Q
from itertools import product
from hashlib import sha256
from pathlib import Path
import json
import sys


def alternate():
    for g,b,d,c,t in product((Q(3,4),Q(1),Q(5,4)),range(-2,3),
                             (Q(-1,4),Q(0),Q(1,4)),range(-2,3),range(1,6)):
        r0=c
        r1=c+d*t
        r2=2*r1-r0
        yield g,b,r0,r1,r2,r1,(abs(r0)+abs(r1)+abs(r2))/3,max(abs(r0),abs(r2))


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,q)) for q in alternate()]
    expected=dict(schema="Z074-paper-v1",known=["1","1"],row_split=["0","0"],held=["-2","-1","0"],
        score=["-1","1","2"],leaked_model=["5/4","-1"],leaked_mid=["0"],re_centered=["-1","0","1"],
        cross_roots=[[],["P"]],uncertainty=["fail","unknown","pass"],
        unknown=["true_reference_error","other_methods"],grid_count=len(rows),
        grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=expected: raise SystemExit("independent check mismatch")
    print("PASS",len(rows),"endpoint relation vs fitted residuals")


if __name__=="__main__":
    main()
