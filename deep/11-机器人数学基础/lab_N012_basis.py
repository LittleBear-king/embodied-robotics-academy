#!/usr/bin/env python3
"""Synthetic basis and observation examples; exact arithmetic, no device IO."""
from fractions import Fraction as Q

def dot(a,b):
    assert len(a)==len(b)
    return sum((Q(x)*Q(y) for x,y in zip(a,b)),Q(0))

def reconstruct(rows,meas):
    (a,b),(c,d)=rows
    u,v=map(Q,meas)
    det=Q(a)*d-Q(b)*c
    if not det: return None
    return ((d*u-b*v)/det,(a*v-c*u)/det)

def combine(v,w,a,b):
    return tuple(Q(a)*x+Q(b)*y for x,y in zip(v,w))

def main():
    rows=((1,0),(2,0))
    s1=(3,0);s2=(3,7)
    obs=lambda s,lines: tuple(dot(r,s) for r in lines)
    assert obs(s1,rows)==obs(s2,rows)==(3,6)
    assert reconstruct(rows,obs(s1,rows)) is None
    assert reconstruct(((1,0),(1,1)),obs(s2,((1,0),(1,1))))==s2
    print("PASS duplicate direction leaves side coordinate unknown; cross direction resolves it")
    eps=Q(1,100)
    r=((1,0),(1,eps))
    meas=obs(s2,r)
    assert reconstruct(r,meas)==s2
    shifted=(meas[0],meas[1]+eps)
    assert reconstruct(r,shifted)==(3,8)
    assert reconstruct(((1,0),(0,1)),(3,Q(701,100)))==(3,Q(701,100))
    print("PASS formal independence does not cancel sensitivity to measured error")
    v,w=(1,0),(1,1)
    assert combine(v,w,1,4)==(5,4)
    assert combine(v,w,5,4)==(9,4)
    assert dot((5,4),w)==9
    assert dot((5,4),w)!=4
    print("PASS nonorthogonal basis coordinates differ from projection coefficients")
if __name__=="__main__": main()
