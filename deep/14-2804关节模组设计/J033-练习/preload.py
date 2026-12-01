"""Synthetic same-state thermal interval and opposed Hertz-like contacts."""
from fractions import Fraction as Q
from itertools import product
from math import sqrt

# manufacturing ranges in micrometres; x dimensionless, u displacement.
G0,FIT,SET=(Q(15),Q(21)),(Q(8),Q(10)),(Q(5),Q(7))
STATES={"cold":((Q(0),Q(".25")),(Q(-1),Q(1))),
        "hot":((Q(".75"),Q(1)),(Q(-2),Q(2)))}


def exact_gap(g0, fit, set_close, x, u):
    g0,fit,set_close,x,u=map(Q,(g0,fit,set_close,x,u))
    if min(g0,fit,set_close)<0 or not 0<=x<=1:
        raise ValueError("outside the synthetic reference setup")
    return g0-fit-set_close-16*x+10*x+u


def envelope(state, broken=False):
    x,u=STATES[state]
    if broken:
        values=[g-f-s-16*xi+10*xo+r for g,f,s,xi,xo,r in product(G0,FIT,SET,x,x,u)]
    else:
        values=[exact_gap(*p) for p in product(G0,FIT,SET,x,u)]
    return min(values),max(values)


def contact(delta_um,k=.8):
    if k <= 0:
        raise ValueError("positive contact coefficient required")
    return k*max(0.,delta_um)**1.5


def symmetric_point(gap_um,k=.8):
    if k <= 0:
        raise ValueError("positive contact coefficient required")
    d=max(0.,-float(gap_um)/2)
    return {"gap_um":gap_um,"compression_each_um":d,
            "internal_each_n":contact(d,k), "small_signal_n_per_um":3*k*sqrt(d)}


def opposed_response(gap_um, u_um, k=.8):
    return contact(-float(gap_um)/2+u_um,k)-contact(-float(gap_um)/2-u_um,k)


if __name__ == "__main__":
    for state in STATES:
        lo,hi=envelope(state)
        print(state, "shared",(float(lo),float(hi)), "lost identity",tuple(map(float,envelope(state,True))))
        print("most closed",symmetric_point(lo),"most open",symmetric_point(hi))
