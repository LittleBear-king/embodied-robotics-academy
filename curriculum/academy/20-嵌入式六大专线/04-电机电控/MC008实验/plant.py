"""A synthetic scalar RL plant. No hardware, command dispatch, or configuration."""
from dataclasses import dataclass
from math import expm1, isfinite
@dataclass(frozen=True)
class Plant:
    r:float
    inductance:float
    dt:float
    def __post_init__(self):
        if any(not isfinite(x) or x<=0 for x in (self.r,self.inductance,self.dt)):
            raise ValueError("positive finite model required")
    def step(self,i,u,e,method="exact"):
        if any(not isfinite(x) for x in (i,u,e)): raise ValueError("nonfinite state/input")
        a=self.dt*self.r/self.inductance
        if method=="exact": k=-expm1(-a)
        elif method=="euler": k=a
        else: raise ValueError("unknown method")
        return i+k*((u-e)/self.r-i)
def trace(plant,initial,samples,method="exact"):
    out=[initial]
    for u,e in samples:
        out.append(plant.step(out[-1],u,e,method))
    return out
if __name__=="__main__":
    p=Plant(2,1,0.25)
    print(trace(p,0,[(6,2)]*4))
