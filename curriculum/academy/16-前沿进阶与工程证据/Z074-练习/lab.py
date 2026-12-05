from fractions import Fraction as F
from itertools import product
from hashlib import sha256
from pathlib import Path
import json
import sys


def fit(points):
    n=len(points)
    xbar=sum(x for x,y in points)/n
    ybar=sum(y for x,y in points)/n
    den=sum((x-xbar)**2 for x,y in points)
    if not den: raise ValueError("rank deficient")
    gain=sum((x-xbar)*(y-ybar) for x,y in points)/den
    return gain,ybar-gain*xbar


def rows(g,b):
    return [(F(x),g*x+b) for x in (0,4,8)]


def residuals(points, model):
    g,b=model
    return tuple(y-g*x-b for x,y in points)


def score(r):
    return sum(r)/len(r),sum(abs(x) for x in r)/len(r),max(map(abs,r))


def groups():
    for g,b,d,c,t in product((F(3,4),F(1),F(5,4)),range(-2,3),
                             (F(-1,4),F(0),F(1,4)),range(-2,3),range(1,6)):
        train=[(F(x),g*x+b) for x in (0,t,2*t)]
        test=[(F(x),(g+d)*x+b+c) for x in (0,t,2*t)]
        model=fit(train+train)
        r=residuals(test,model)
        yield model+r+score(r)


def guard(left,right):
    return sorted(set(left)&set(right))


def main():
    out=Path(sys.argv[1]); out.mkdir()
    A=rows(F(1),F(1)); B=rows(F(1),F(1)); C=rows(F(5,4),F(-1))
    known=fit([A[0],A[2],B[0],B[2]])
    leaky=fit([C[0],C[2]])
    frozen=residuals(C,known)
    off=score(frozen)[0]
    r=list(groups())
    render=lambda s:list(map(str,s))
    cases=[{"train":["P","fixture-A"],"held":["Q","fixture-C"]},
           {"train":["P","fixture-A"],"held":["P","fixture-C"]}]
    res=dict(schema="Z074-paper-v1",known=render(known),
       row_split=render(residuals([A[1],B[1]],known)), held=render(frozen),score=render(score(frozen)),
       leaked_model=render(leaky),leaked_mid=render(residuals([C[1]],leaky)),
       re_centered=render(tuple(x-off for x in frozen)),
       cross_roots=[guard(c["train"],c["held"]) for c in cases],
       uncertainty=["fail","unknown","pass"],unknown=["true_reference_error","other_methods"],
       grid_count=len(r),grid_digest=sha256("".join(";".join(map(str,s))+"\n" for s in r).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(res,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
