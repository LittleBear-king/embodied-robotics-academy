#!/usr/bin/env python3
"""Rational paper examples for N003. No devices or files are read."""
from fractions import Fraction

F=Fraction
SECONDS={"s":F(1),"ms":F(1,1000),"us":F(1,10**6),"ns":F(1,10**9)}

def time_seconds(value, unit):
    try:
        k=SECONDS[unit]
    except KeyError:
        raise ValueError("missing or unsupported time unit") from None
    return F(value)*k

def rate(delta, span, unit):
    t=time_seconds(span,unit)
    if t<=0:
        raise ValueError("measurement duration must be positive")
    return F(delta)/t

def modular_step(a,b,width,max_abs, same_epoch):
    n=2**width
    if not same_epoch or not (0<=a<n and 0<=b<n and 0<=max_abs<n//2):
        return None
    c=((b-a+n//2)%n)-n//2
    return c if abs(c)<=max_abs else None

def squared_scale_check(mm,gram,inertia_g_mm2):
    return F(mm)/10**3,F(gram)/10**3,F(inertia_g_mm2)/10**9

def budget(samples):
    stats={}
    for elapsed,unit in samples:
        key=time_seconds(elapsed,unit)
        stats[key]=stats.get(key,0)+1
    return stats

def main():
    assert time_seconds(5,"ms")==time_seconds(5000,"us")==F(1,200)
    assert rate(3,5,"ms")==600
    assert rate(3,5,"s")==F(3,5)
    for val,unit in [(1,""),(0,"ms"),(-4,"us")]:
        try:
            rate(3,val,unit)
        except ValueError:
            continue
        raise AssertionError("bad rate accepted")
    print("PASS units, thousand-fold speed trap and bad clocks")
    assert modular_step(65530,4,16,10,True)==10
    assert modular_step(4,65530,16,10,True)==-10
    assert modular_step(65530,4,16,9,True) is None
    assert modular_step(65530,4,16,10,False) is None
    assert modular_step(0,32768,16,32767,True) is None
    assert 2**16 * time_seconds(10,"ms")==F(16384,25)
    print("PASS digital wrap; proof of local branch, half-period ambiguity and epoch")
    assert squared_scale_check(120,80,8400)==(F(3,25),F(2,25),F(21,2500000))
    assert 50*F(1,10**6)*600==F(3,100)
    assert budget([(750,"us"),(1,"ms"),(2000,"us"),(5,"ms")])=={
        F(3,4000):1,F(1,1000):1,F(1,500):1,F(1,200):1
    }
    nominal=F(1,1000)
    enc_in_ticks=F(1,50)
    observed_rate_uncert=enc_in_ticks/nominal
    assert observed_rate_uncert==20
    print("PASS squared units, 50 ppm example and sampling/quantization scale")

if __name__=="__main__":
    main()
