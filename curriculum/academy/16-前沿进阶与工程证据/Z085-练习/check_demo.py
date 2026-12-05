from pathlib import Path
from fractions import Fraction as Q
from itertools import product
from hashlib import sha256
import json
import sys


def alternate():
    for a,b,d,ca,cb in product(range(1,5),range(1,5),range(-2,3),(Q(0),Q(1,2)),(Q(0),Q(1,2))):
        center=Q(b-a)+(cb-ca)/2
        amp=abs(center)
        st="pass" if amp==0 else "fail" if amp>1 else "unknown"
        yield a,b+d+cb,b,a+d+ca,b-a+d+cb,b-a-d-ca,center,st


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,r)) for r in alternate()]
    exp=dict(schema="Z085-paper-v1",balanced=["4","6","5","5","2","0","1"],
        carry=["4","13/2","5","5","5/2","0","5/4"],
        independent=["-1/4","3/4","unknown"],shared=["1/4","1/4","pass"],
        same_numerals=["1","1"],decoded=["1","-1"],open=["missing_pair","real_interchangeability"],
        grid_count=len(rows),grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=exp:raise SystemExit("independent mismatch")
    print("PASS",len(rows),"symbolic drift cancellation and centered interval comparison")
if __name__=="__main__":main()
