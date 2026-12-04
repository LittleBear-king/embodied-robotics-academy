"""Offline interval model, integer microseconds; no hardware interfaces."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Interval:
    lo:int
    hi:int
    def __post_init__(self):
        if self.lo>self.hi: raise ValueError("reversed interval")

def aperture(edge,delay,setup,hold):
    if min(delay.lo,setup,hold)<0: raise ValueError("negative timing")
    return Interval(edge.lo+delay.lo-setup, edge.hi+delay.hi+hold)

def classify(window, old, new, transition=None, evidence=None):
    if (old,new) not in [(0,1),(1,0)]: raise ValueError("one transition required")
    if evidence is None or window.lo<evidence.lo or window.hi>evidence.hi:
        return "insufficient"
    if transition is None: return f"guaranteed-{old}"
    # endpoints touching count as ambiguous; no knowledge inside transition
    if window.hi<transition.lo: return f"guaranteed-{old}"
    if window.lo>transition.hi: return f"guaranteed-{new}"
    return "ambiguous"

if __name__=="__main__":
    w=aperture(Interval(99,101),Interval(3,5),2,1)
    print("required:", w.lo,w.hi)
    for label,t in [('A',Interval(94,98)),('B',Interval(105,105)),('C',Interval(109,111))]:
        print(label,classify(w,0,1,t,Interval(90,120)))
