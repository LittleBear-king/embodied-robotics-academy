"""Synthetic quantizer, no messaging, drivers, or configuration."""
from fractions import Fraction as F
from dataclasses import dataclass
@dataclass(frozen=True)
class Schema:
    lsb:F
    width:int
    unit:str
    reserved:int|None=None
    def limits(self):
        if self.width<2 or self.lsb<=0 or not self.unit: raise ValueError("schema")
        return -(1<<(self.width-1)),(1<<(self.width-1))-1

def round_away(x):
    mag=abs(x)
    n,d=mag.numerator,mag.denominator
    return (1 if x>=0 else -1)*((2*n+d)//(2*d))
def encode(value,unit,s):
    lo,hi=s.limits()
    if unit!=s.unit: raise ValueError("unit")
    raw=round_away(F(value)/s.lsb)
    if not lo<=raw<=hi or raw==s.reserved: raise ValueError("out of encoding range")
    return raw
def decode(raw,unit,s):
    lo,hi=s.limits()
    if unit!=s.unit or type(raw) is not int or not lo<=raw<=hi or raw==s.reserved:
        raise ValueError("invalid raw")
    return raw*s.lsb
if __name__=='__main__':
    s=Schema(F(1,256),8,'N m',-128)
    print(encode(F(3,8),'N m',s),decode(96,'N m',s))
