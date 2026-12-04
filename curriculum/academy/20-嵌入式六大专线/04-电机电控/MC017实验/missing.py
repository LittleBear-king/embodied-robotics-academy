"""Synthetic coverage: no waveform generation, actuation or device I/O."""
from fractions import Fraction as F
from dataclasses import dataclass
@dataclass(frozen=True)
class Slot:
    t:int
    dwell:int
    value:F
    path_ok:bool=True

def inspect(slots,guard,capture):
    if guard<0 or capture<=0: raise ValueError("invalid policy")
    out=[]
    prev=None
    for s in slots:
        if s.dwell<0 or (prev is not None and s.t<=prev):
            raise ValueError("invalid time or dwell")
        prev=s.t
        if not s.path_ok: out.append((s.t,'no-path',None))
        elif s.dwell<2*guard+capture: out.append((s.t,'short-window',None))
        else: out.append((s.t,'valid',F(s.value)))
    return out
def stats(rows):
    rows=list(rows)
    valid=[v for _,label,v in rows if label=='valid']
    return (len(valid),len(rows),sum(v*v for v in valid)/len(valid) if valid else None)
if __name__=='__main__':
    rows=inspect([Slot(0,5,F(2)),Slot(1,2,F(9)),Slot(2,5,F(0))],1,2)
    print(rows,stats(rows))
