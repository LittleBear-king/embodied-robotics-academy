from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def results(y1,y2):
    m=y2-y1
    b=y1-m
    return m,b


def cases():
    for p,q,beta,k in product(range(-4,5),range(-4,5),range(-2,3),range(1,5)):
        e1=F(p,20)+F(beta,30)
        e2=F(q,20)+F(beta,30)
        y1=F(5*k)+e1
        y2=F(8*k)+e2
        m,b=results(y1,y2)
        yield (m,b,m+b,2*m+b)


def limits(it):
    a=list(it)
    return [str(min(a)),str(max(a))]


def main():
    out=Path(sys.argv[1])
    out.mkdir()
    y1=(F(49,10),F(51,10))
    y2=(F(39,5),F(41,5))
    fits=[results(x,y) for x,y in product(y1,y2)]
    m=(F(2),F(5,2),F(3))
    j=tuple(x*F(3,5) for x in m)
    ratio_joint=tuple(y/x for x,y in zip(m,j))
    ratio_ind=[y/x for x,y in product(m,j)]
    rows=list(cases())
    digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest()
    rate=lambda p: (1-p)/20+p*F(4,5)
    data=dict(schema="Z071-paper-v1",rank_one=int(1),identified=list(map(str,results(F(5),F(8)))),
       m=limits(x for x,_ in fits),b=limits(y for _,y in fits),
       corners=[list(map(str,row)) for row in fits],example_wrong_vertex=str(F(33,10)+F(12,5)),
       shared=[list(map(str,results(F(5)+x,F(8)+x))) for x in (F(-1,10),F(1,10))],
       ratio_joint=limits(ratio_joint),ratio_independent=limits(ratio_ind),counts=[len(ratio_joint),len(ratio_ind)],
       mixture=[str(rate(F(1,10))),str(rate(F(1,2)))],unknown=["real_distribution","true_support"],
       grid_count=len(rows),grid_digest=digest)
    (out/"report.json").write_text(json.dumps(data,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
