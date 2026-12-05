from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def other():
    for a,k,g,c,s,u,t in product(range(8),range(1,5),range(1,4),
        (Q(1,2),Q(1),Q(2)),(Q(0),Q(1),Q(2)),(Q(0),Q(1,4)),(Q(1,2),Q(1))):
        h=Q(a-k) if a>k else Q(0)
        r=h*(c*h-s)
        d=abs(r)
        if d+u<=t: j="pass"
        elif d-u>t: j="fail"
        else:j="unknown"
        yield g*a+s*h,g*a+c*h*h,r,j


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    seq=[";".join(map(str,r)) for r in other()]
    expected=dict(schema="Z075-paper-v1",load=["0","1","2","3","4"],reference=["0","2","4","7","12"],
      predictions=[["0","2","4","6","8"],["0","2","4","7","10"]],residuals=[["0","0","0","1","4"],["0","0","0","0","2"]],
      external_mae=["5/2","1"],tolerance=["pass","pass","pass","unknown","fail"],lever_proxy=["2","6"],
      scope=["common_support","common_support","common_support","extrapolation","extrapolation"],
      unknown=["real_capacity","unseen_profiles"],grid_count=len(seq),
      grid_digest=sha256(("\n".join(seq)+"\n").encode()).hexdigest())
    if got!=expected: raise SystemExit("independent check mismatch")
    print("PASS",len(seq),"factorized residual and absolute interval comparison")


if __name__=="__main__":
    main()
