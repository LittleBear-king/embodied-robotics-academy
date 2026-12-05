from fractions import Fraction as F
from itertools import product
from hashlib import sha256
from pathlib import Path
import json
import sys


def moments(a,b,l):
    pts=((-l,a),(l,b))
    m=sum(w for x,w in pts)
    h=sum(x*w for x,w in pts)
    i=sum(x*x*w for x,w in pts)
    c=h/m
    center=sum((x-c)**2*w for x,w in pts)
    return m,h,i,c,center,m*i-h*h


def covariance(rows):
    n=len(rows)
    x=sum(a for a,_ in rows)/n
    y=sum(b for _,b in rows)/n
    var=lambda s:F(sum(z*z for z in s),n)
    return F(sum((a-x)*(b-y) for a,b in rows),n), var(a+b for a,b in rows),var(a-b for a,b in rows)


def grid():
    for a,b,l,offset in product(range(1,9),range(1,9),(F(1,3),F(1),F(2)),range(-3,4)):
        m,h,i,c,ic,det=moments(F(a),F(b),l)
        shifted=sum(w*(x-offset)**2 for x,w in ((-l,a),(l,b)))
        yield (m,h,i,c,ic,det,shifted)


def main():
    out=Path(sys.argv[1]); out.mkdir()
    A=moments(F(1),F(3),F(1))
    B=moments(F(1),F(5),F(2))
    combos=list(product((A[0],B[0]),(A[1],B[1]),(A[2],B[2])))
    invalid=[(m,h,i,m*i-h*h) for m,h,i in combos if m*i<h*h]
    pm=[F(-1),F(1)]
    cov=[covariance(list(zip(pm,pm))),covariance(list(product(pm,pm))),covariance(list(zip(pm,reversed(pm))))]
    diag=(F(1),F(1),F(5,2))
    widths=[(sum(diag)-2*x)/2 for x in diag]
    count_a=4;count_b=1
    rows=list(grid())
    result=dict(schema="Z073-paper-v1",cohorts=[list(map(str,A)),list(map(str,B))],
        box=[len(combos),len(invalid)],invalid=[list(map(str,z)) for z in invalid],
        covariance=[list(map(str,z)) for z in cov],second_moments=list(map(str,widths)),
        rejected_mix_before="1/2",rejected_mix_after=str(F(count_b,count_a+count_b)),
        unknown=["true_prior","unseen_batches"],grid_count=len(rows),
        grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
