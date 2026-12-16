"""Paper signed drops and uncertainty ledgers; no real equipment or design inputs."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Span:
    lo: int
    hi: int
    unit: str
    epoch: str = "paper-e1"

    def support(self):
        return tuple(range(self.lo, self.hi+1))


def hull(items):
    collect = tuple(items)
    if not collect:
        raise ValueError("empty support")
    return min(collect), max(collect)


def bounds(flow, opposition):
    if flow.unit != "paper-flow" or opposition.unit != "paper-slope":
        return "DIMENSION_MISMATCH"
    if (flow.epoch, opposition.epoch) != ("paper-e1", "paper-e1"):
        return "EPOCH_MISMATCH"
    if flow.lo > flow.hi or opposition.lo > opposition.hi or opposition.lo < 0:
        return "MALFORMED_SCOPE"
    fast = hull(F(x)*F(y) for x,y in product((flow.lo,flow.hi),
                                            (opposition.lo,opposition.hi)))
    footprint = hull(F(x)*F(x)*F(y) for x,y in
                     product((flow.lo,flow.hi,*((0,) if flow.lo<=0<=flow.hi else ())),
                             (opposition.lo,opposition.hi)))
    direct = tuple((F(a)*F(b),F(a)*F(a)*F(b)) for a,b in
                   product(flow.support(),opposition.support()))
    if (fast,footprint) != tuple(hull(v) for v in zip(*direct,strict=True)):
        raise RuntimeError("corner rules and whole finite support disagree")
    return fast,footprint


f,r = Span(-2,3,"paper-flow"), Span(1,2,"paper-slope")
examples = (
    ("signed-mixed", f,r, ((-4,6),(0,18))),
    ("flow-only-reverse", replace(f,hi=-1),r, ((-4,-1),(1,8))),
    ("zero-card", replace(f,lo=0,hi=0),r, ((0,0),(0,0))),
    ("same-numbers-wrong-unit", replace(f,unit="paper-slope"),r, "DIMENSION_MISMATCH"),
    ("same-numbers-old-epoch", f,replace(r,epoch="paper-e2"),"EPOCH_MISMATCH"),
    ("negative-symbolic-slope", f,replace(r,lo=-1),"MALFORMED_SCOPE"),
)
for label,a,b,expected in examples:
    result=bounds(a,b)
    if result!=expected:
        raise RuntimeError(label+f": {result!r} != {expected!r}")
    print(f"{label}: "+(result if isinstance(result,str) else
                         f"signed={tuple(map(str,result[0]))},square={tuple(map(str,result[1]))}"))

# A synthetic dependence example; every world shares a single integer x.
x=range(-2,4)
a = tuple(F(2)*g for g in x)
b = tuple(-F(2)*g for g in x)
coupled = hull(s+t for s,t in zip(a,b,strict=True))
uncoupled = hull(s+t for s,t in product(a,b))
if coupled != (0,0) or uncoupled != (-10,10):
    raise RuntimeError("joint-support control")
print(f"claimed-shared-variable: paired={tuple(map(str,coupled))}, "
      f"independent-outer-hull={tuple(map(str,uncoupled))}")
