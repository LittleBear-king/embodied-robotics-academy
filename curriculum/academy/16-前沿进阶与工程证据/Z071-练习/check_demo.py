from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def independent():
    for p,q,beta,k in product(range(-4,5),range(-4,5),range(-2,3),range(1,5)):
        m=Q(60*k+q-p,20)
        b=Q(120*k+6*p-3*q+2*beta,60)
        yield m,b,Q(300*k+3*p+2*beta,60),Q(480*k+3*q+2*beta,60)


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,r)) for r in independent()]
    expected=dict(schema="Z071-paper-v1",rank_one=1,identified=["3","2"],m=["27/10","33/10"],b=["8/5","12/5"],
        corners=[["29/10","2"],["33/10","8/5"],["27/10","12/5"],["31/10","2"]],example_wrong_vertex="57/10",
        shared=[["3","19/10"],["3","21/10"]],ratio_joint=["3/5","3/5"],ratio_independent=["2/5","9/10"],
        counts=[3,9],mixture=["1/8","17/40"],unknown=["real_distribution","true_support"],
        grid_count=len(rows),grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if expected!=got:
        raise SystemExit("unexpected values: "+", ".join(sorted(x for x in expected.keys()|got.keys() if got.get(x)!=expected.get(x))))
    print("PASS",len(rows),"independent integer-numerator rows and fixed paper controls")


if __name__=="__main__":
    main()
