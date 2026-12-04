"""Offline hypothetical clamp screening; mV / ohm => mA."""
from fractions import Fraction

def screen(source, clamp, series, limit, destination_off):
    if destination_off is None: return "unknown-domain",None
    if not destination_off: return "out-of-scope",None
    if source is None or clamp is None or series is None or limit is None:
        return "missing-evidence",None
    a,b=source; c,d=clamp; r,s=series
    if a>b or c>d or r>s or r<=0 or limit<0:
        raise ValueError("invalid bounds")
    low=Fraction(max(0,a-d),s)
    high=Fraction(max(0,b-c),r)
    label=("exceeds" if low>limit else "within-assumed-limit" if high<=limit
           else "cannot-exclude-exceeding")
    return label,(low,high)

if __name__=="__main__":
    print(screen((3000,3300),(250,500),(10000,12000),Fraction(1,4),True))
