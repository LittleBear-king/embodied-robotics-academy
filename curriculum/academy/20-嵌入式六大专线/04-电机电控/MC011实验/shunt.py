"""Synthetic algebra using exact decimal strings/Fractions; no hardware I/O."""
from fractions import Fraction as F
def map_current(code,bits,reference,offset,gain,resistance):
    if type(bits) is not int or not 1<=bits<=24 or type(code) is not int:
        raise ValueError("invalid count")
    if not all(F(x)>0 for x in (reference,gain,resistance)): raise ValueError("invalid scale")
    high=(1<<bits)-1
    if code<0 or code>high: raise ValueError("out of range")
    if code in (0,high): return "rail-censored",None
    v=F(code)*F(reference)/high
    return "synthetic",(v-F(offset))/(F(gain)*F(resistance))
if __name__=='__main__':
    for n in (4,5,6,15): print(n,map_current(n,4,"3","1","10","0.02"))
