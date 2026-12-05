from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def integer_branch(xs,g,k,l,c,ini):
    efforts=[l*k*(x-g) if x>g else Q(0) for x in xs]
    for n,t in enumerate(efforts,1):
        heat=(t/3)**2
        h=c**n*ini+sum(c**(n-1-j)*(a/3)**2 for j,a in enumerate(efforts[:n]))
        yield t/l,t,heat,h


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[]
    for xs,g,k,l,c,i in product(product(range(4),repeat=3),range(3),(Q(1),Q(2)),
                      (Q(1,2),Q(3,2)),(Q(0),Q(1,2),Q(3,4)),(Q(0),Q(1))):
        rows.extend(";".join(map(str,row)) for row in integer_branch(xs,g,k,l,c,i))
    expected=dict(schema="Z081-paper-v1",design=dict(normal=[0,1,2,3],challenge=[4],gap="1",slope="2",
        lever="3/2",retention="1/2",initial="0",bound="5"),
        table=[["0","0","0","0"],["0","0","0","0"],["2","3","1","1"],["4","6","4","9/2"],["6","9","9","45/4"]],
        thermal_cap=["pass","pass","pass","pass","fail"],full_reverse=["9","17/2","21/4","21/8","21/16"],
        roles=dict(R="expected",S="challenge",U="unknown",X="excluded_identity"),
        synthetic_missing_input=["0","0",None,None,None],shifted=["0","1","3","5","7"],
        unknown=["physical_contact","real_thermal_margin"],grid_rows=len(rows),
        grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=expected:raise SystemExit("independent mismatch")
    print("PASS",len(rows),"branch definition and unfolded normalized memory")
if __name__=="__main__":main()
