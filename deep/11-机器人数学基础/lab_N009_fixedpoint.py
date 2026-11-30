#!/usr/bin/env python3
"""Exact arithmetic for synthetic fixed-point and overflow checks."""
from fractions import Fraction as F
from math import trunc

def round_even(x):
    x=F(x)
    a=x.numerator//x.denominator
    d=x-a
    if d<F(1,2): return a
    if d>F(1,2): return a+1
    return a if a%2==0 else a+1

def code(x,frac_bits,rule):
    return rule(F(x)*2**frac_bits)

def limits(width):
    return -2**(width-1),2**(width-1)-1

def narrow(x,width,policy):
    a,b=limits(width)
    if a<=x<=b: return x
    if policy=="fail": raise OverflowError("out of signed range")
    if policy=="saturate": return min(max(x,a),b)
    if policy=="demonstrate_wrap": return ((x-a)%2**width)+a
    raise ValueError("unknown policy")

def main():
    x=[F("0.18")]*8
    i_trunc=sum(code(v,3,trunc) for v in x)
    i_even=sum(code(v,3,round_even) for v in x)
    total_round=code(sum(x),3,round_even)
    assert (i_trunc,i_even,total_round)==(8,8,12)
    near=[F("0.2")]*8
    assert sum(code(v,3,trunc) for v in near)==8
    assert sum(code(v,3,round_even) for v in near)==16
    assert code(sum(near),3,round_even)==13
    assert [round_even(F(n,2)) for n in (-5,-3,-1,1,3,5)]==[-2,-2,0,0,2,2]
    assert trunc(F(-6,4))==-1 and (-6)//4==-2
    print("PASS bias, rounding location, signed rounding and exact ties")
    fa=fb=4
    a=code(F("1.5"),fa,round_even);b=code(F("1.25"),fb,round_even)
    assert (a,b,a*b)==(24,20,480)
    assert round_even(F(a*b,2**4))==30 and F(a*b,2**(fa+fb))==F("1.875")
    assert narrow(120+20,8,"saturate")==127
    assert narrow(120+20,8,"demonstrate_wrap")==-116
    try: narrow(120+20,8,"fail")
    except OverflowError: pass
    else: raise AssertionError("expected overflow")
    print("PASS scaled product, exact sign change on illustrative wrap, explicit fail")
    a,b=limits(16);assert (a,b)==(-32768,32767)
    assert 8*4095<=b and 9*4095>b
    assert 1365*24<=b and 1366*24>b
    assert -a>b
    pos=[120,20,-20]
    safe=sum(pos)
    early=0
    for x in pos:
        early=narrow(early+x,8,"saturate")
    assert (safe,early)==(120,107)
    print("PASS worst-case contribution count, minimum-sign trap, early saturation order")
if __name__=="__main__": main()
