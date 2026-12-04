"""Exact rational optimizer-state example. No ML framework or model required."""
from dataclasses import dataclass, field
from fractions import Fraction as F
import json
@dataclass
class State:
    w: F=F(2)
    velocity: F=F(1)
    step: int=7
    seen: int=0
    trace: list=field(default_factory=list)
    def apply(self,g):
        self.velocity=F(1,2)*self.velocity+g
        self.w=(1-F(1,100))*self.w-F(1,10)*self.velocity
        self.step+=1
    def snapshot(self):
        return {k:str(getattr(self,k)) for k in ("w","velocity","step","seen")}

def update(state,workers,wrong_zero_step=False):
    """workers are lists of microbatches of target values. Compute all at old w."""
    total=0; grad=F(0)
    for micros in workers:
        for targets in micros:
            state.seen+=1
            grad+=sum((state.w-F(y) for y in targets), F(0))
            total+=len(targets)
    if total: state.apply(grad/total)
    elif wrong_zero_step: state.apply(F(0))
    state.trace.append((total, str(grad), bool(total or wrong_zero_step)))
    return state

if __name__=="__main__":
    print(json.dumps({name:update(State(),w,b).snapshot() for name,w,b in
        [("empty_skip",[[[]],[[]]],False),("empty_zero",[[[]],[[]]],True),
         ("mixed",[[[],[1,3]],[[],[0]]],False)]},indent=2))
