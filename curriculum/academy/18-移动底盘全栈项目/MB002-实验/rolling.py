"""Only synthetic measurements; length is in micrometres. No hardware calls."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q

CPR=1024
@dataclass(frozen=True)
class Trial:
    label: str
    condition: str       # wheel, load and surface together
    start_um: int
    end_um: int
    ticks: int           # signed, unwrapped wheel-side delta
    distance_bound_um: int = 1000    # bound on the complete difference
    count_bound: int = 1             # inclusive bound on sub-count phase error

@dataclass(frozen=True)
class Span:
    lo: Q
    hi: Q
    def intersect(self,other):
        lo,hi=max(self.lo,other.lo),min(self.hi,other.hi)
        return Span(lo,hi) if lo<=hi else None

def feasible(row):
    d=row.end_um-row.start_um
    if row.count_bound<0 or row.distance_bound_um<0: raise ValueError("negative bound")
    if abs(d)<=row.distance_bound_um or abs(row.ticks)<=row.count_bound:
        raise ValueError("span too small to divide")
    if (d>0)!=(row.ticks>0): raise ValueError("direction conflict")
    d,n,e,k=abs(d),abs(row.ticks),row.distance_bound_um,row.count_bound
    return Span(Q(CPR*(d-e),n+k),Q(CPR*(d+e),n-k))

def fit(rows):
    if not rows:raise ValueError("empty training set")
    if len({row.condition for row in rows})!=1:raise ValueError("mixed conditions")
    if len({row.label for row in rows})!=len(rows):raise ValueError("duplicate IDs")
    span=feasible(rows[0])
    for row in rows[1:]:
        s=feasible(row)
        span=span.intersect(s) if span is not None else None
    return span

def validate(training,held):
    if held.label in {row.label for row in training}:raise ValueError("holdout reused")
    if not training or held.condition!=training[0].condition:return "域外"
    span=fit(training)
    if span is None:return "训练矛盾"
    return "相容" if span.intersect(feasible(held)) else "反证"

cond='左轮/载荷A/干燥纸面'
T=(Trial("A",cond,120000,430200,1024),Trial("B",cond,70000,3170400,10240),
   Trial("C",cond,1680000,129900,-5120))
H=Trial("D",cond,50000,1910400,6144)
def example():
    for r in T:
        s=feasible(r);print(r.label, f"{float(s.lo/1000):.6f} .. {float(s.hi/1000):.6f} mm/rev")
    s=fit(T)
    print("fit",f"{float(s.lo/1000):.6f} .. {float(s.hi/1000):.6f} mm/rev")
    for held in [H,replace(H,label="F",end_um=1930000),replace(H,label="G",condition="左轮/载荷B/干燥纸面")]:
        print(held.label,validate(T,held))
if __name__=='__main__':example()
