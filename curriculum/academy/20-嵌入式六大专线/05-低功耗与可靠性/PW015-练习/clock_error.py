"""Synthetic interval enclosure for drift; never programs a real alarm."""
from fractions import Fraction as F
def envelope(ms,ppm,quant_ms,jitter_ms,restore_min,restore_max):
    args=(ms,ppm,quant_ms,jitter_ms,restore_min,restore_max)
    if any(type(x) is not int or x<0 for x in args) or not ms or ppm>=1000000 or restore_min>restore_max:
        raise ValueError("unknown or invalid bound")
    r=F(ppm,1000000)
    early=F(ms)/(1+r)-ms-quant_ms-jitter_ms
    late=F(ms)/(1-r)-ms+quant_ms+jitter_ms
    return early+restore_min,late+restore_max
def decision(bounds,max_early,max_late):
    if type(max_early) is not int or type(max_late) is not int or min(max_early,max_late)<0:
        raise ValueError("invalid application contract")
    return bounds[0]>=-max_early and bounds[1]<=max_late
if __name__=="__main__":
    z=envelope(1000,0,1,2,3,5)
    assert z==(0,8) and decision(z,0,8) and not decision(z,0,7)
    short=envelope(1000,50,1,2,3,5)
    long=envelope(600000,50,1,2,3,5)
    assert -1<short[0]<0 and 8<short[1]<9
    assert -30<long[0]<-29 and 38<long[1]<39
    assert decision(short,1,9) and not decision(long,1,9)
    assert envelope(2000,0,0,0,0,0)==(0,0)
    for x in [(0,1,1,1,1,1),(1,1000000,1,1,1,1),(1,1,1,1,3,2),(1,True,1,1,1,1)]:
        try: envelope(*x)
        except ValueError: pass
        else: raise AssertionError("invalid time-domain input accepted")
    print(short,long)
