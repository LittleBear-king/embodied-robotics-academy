from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from hashlib import sha256
import json
import sys


def alternate():
    for h,j,u,k,m in product(range(-2,3),range(-2,3),(Q(0),Q(1,8),Q(1,4)),
                              (Q(1,8),Q(1,4)),range(16)):
        d=Q(h-j,8)
        edge=abs(d)
        ans="pass" if edge+u<=k else "fail" if edge-u>k else "unknown"
        a=Q(1,2)+d
        can=(m&5)==5 or (m&10)==10
        yield a,a-u,a+u,ans,int(can)


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    seq=[";".join(map(str,row)) for row in alternate()]
    expected=dict(schema="Z083-paper-v1",nominal="1/2",independent=["0","1"],common=["1/2","1/2"],
        lower_hard=["1/4","3/4"],counts=[7,9],inspected=["pass","unknown","fail"],
        path=[True,False,True],hypothetical_cp="1",hypothetical_cpk="1/2",
        unknown=["real_process_capability","actual_fit","fabrication_status"],
        grid_count=len(seq),grid_digest=sha256(("\n".join(seq)+"\n").encode()).hexdigest())
    if got!=expected:raise SystemExit("independent check mismatch")
    print("PASS",len(seq),"absolute interval test and explicit path witnesses")
if __name__=="__main__":main()
