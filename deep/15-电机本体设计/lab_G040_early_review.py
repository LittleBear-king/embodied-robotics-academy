"""Two levels of invented evidence and exact interval arithmetic only."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


def span(*xs):
    match tuple(map(F,xs)):
        case (a,b) if 0<=a<=b:
            return a,b
        case _:
            raise ValueError("ordered nonnegative endpoints required")


CAP=F("1.0")


@dataclass(frozen=True)
class Inputs:
    name: str
    i: tuple
    r: tuple
    t_coeff: tuple
    omitted: tuple | None  # explicitly bounded contribution, or absent evidence


BASE=Inputs("nominal screen",span(".9","1.1"),span(".3",".4"),
            span("1.8","2"),None)
NARROW=Inputs("level-2 inside",span(".98","1.02"),span(".32",".34"),
              span("1.85","1.9"),span(".08",".12"))
CASES=(
    BASE,
    replace(BASE,name="coarse known but straddles",omitted=span(".08",".25")),
    NARROW,
    replace(NARROW,name="level-2 straddles",omitted=span(".25",".4")),
    replace(NARROW,name="level-2 outside",omitted=span(".45",".5")),
    replace(NARROW,name="edge exactly touches",i=span(1,1),r=span(".4",".4"),
            t_coeff=span(2,2),omitted=span(".2",".2")),
)


def expression(i,r,t_coeff,other):
    return t_coeff*i*i*r+other


def endpoint_bound(record):
    if record.omitted is None:
        return None
    return tuple(expression(record.i[k],record.r[k],record.t_coeff[k],record.omitted[k])
                 for k in (0,1))


def all_corners(record):
    if record.omitted is None:
        return None
    p=[expression(*values) for values in product(record.i,record.r,record.t_coeff,record.omitted)]
    return min(p),max(p)


def state(bounds):
    if bounds is None:
        return "UNKNOWN"
    lo,hi=bounds
    return "PAPER INSIDE" if hi<=CAP else "PAPER OUTSIDE" if lo>CAP else "STRADDLES"


def verify():
    rows=[]
    for x in CASES:
        bound=endpoint_bound(x)
        assert bound==all_corners(x)
        rows.append((x,bound,state(bound)))
    assert [r[2] for r in rows]==["UNKNOWN","STRADDLES","PAPER INSIDE","STRADDLES",
                                  "PAPER OUTSIDE","PAPER INSIDE"]
    assert rows[1][1]==(F("0.5174"),F("1.218"))
    assert rows[2][1]==(F("0.6485568"),F("0.7920984"))
    assert rows[5][1]==(CAP,CAP)
    assert state((CAP,CAP+F(".01")))=="STRADDLES"
    assert expression(F(1),F(".35"),F("1.9"),F(0))==F(".665")
    # A clean nominal point and a status-changing nonzero remainder.
    assert state((F(".665"),F(".665")))!=(rows[0][2])
    return rows


if __name__=="__main__":
    rows=verify()
    print("PASS: endpoint proof, independent all corners, incomplete/straddle/edge witnesses")
    print("nominal low-level point, not an upper bound:",float(expression(F(1),F(".35"),F("1.9"),F(0))))
    for record,band,label in rows:
        print(record.name,None if band is None else tuple(map(float,band)),label)
    print("TEACHING ONLY: invented proxy and cap; no prototype or product approval.")
