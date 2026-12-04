"""Finite affine alignment of prequalified, same-era paper marker pairs."""
from fractions import Fraction


def interval(value):
    a, b = value
    if type(a) is not int or type(b) is not int or a > b:
        raise ValueError("invalid closed integer interval")
    return a, b


def map_interval(anchors, source):
    (m0,x0,y0),(m1,x1,y1)=anchors
    if (any(not isinstance(m,str) or not m for m in (m0,m1))
            or m0 == m1 or any(type(x) is not int for x in (x0,x1))
            or x0 >= x1):
        raise ValueError("invalid marker identities or source ordering")
    p0,p1=interval(y0)
    q0,q1=interval(y1)
    lo,hi=interval(source)
    if p1 >= q0 or not x0 <= lo <= hi <= x1:
        raise ValueError("strict order or interpolation scope missing")
    wlo,whi=Fraction(lo-x0,x1-x0),Fraction(hi-x0,x1-x0)
    return (1-wlo)*p0+wlo*q0, (1-whi)*p1+whi*q1


def compare(anchors, source, target, tolerance):
    lo,hi=map_interval(anchors,source)
    a,b=interval(target)
    if type(tolerance) is not int or tolerance < 0:
        raise ValueError("invalid tolerance")
    gap=(lo-b,hi-a)
    if -tolerance <= gap[0] <= gap[1] <= tolerance:
        return gap,"within"
    if gap[1] < -tolerance or gap[0] > tolerance:
        return gap,"outside"
    return gap,"uncertain"
