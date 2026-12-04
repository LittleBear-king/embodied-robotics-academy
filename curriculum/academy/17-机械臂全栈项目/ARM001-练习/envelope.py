"""Teaching-only, planar, unlimited 2R position + independent tool orientation."""
from dataclasses import dataclass
import math
from enum import Enum

class Result(str, Enum):
    INSIDE="全公差几何可达"
    OUTSIDE="全公差几何不可达"
    MIXED="公差跨界"

@dataclass(frozen=True)
class Task:
    x:float
    y:float
    phi_deg:float=0.0
    error_radius:float=4.0

def evaluate(task, L1=110., L2=85., d=20.):
    vals=(task.x,task.y,task.phi_deg,task.error_radius,L1,L2,d)
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in vals):
        raise ValueError("finite numeric values required")
    if min(L1,L2)<=0 or min(d,task.error_radius)<0:
        raise ValueError("bad geometry")
    phi=math.radians(task.phi_deg)
    w=(task.x-d*math.cos(phi),task.y-d*math.sin(phi))
    r=math.hypot(*w); lo=max(0.,r-task.error_radius); hi=r+task.error_radius
    inner,outer=abs(L1-L2),L1+L2
    if inner<=lo and hi<=outer: outcome=Result.INSIDE
    elif hi<inner or lo>outer: outcome=Result.OUTSIDE
    else: outcome=Result.MIXED
    return w,(lo,hi),outcome

if __name__=="__main__":
    for name,t in [('料盘中心',Task(170,0)),('外沿',Task(215,0)),
                   ('远箱',Task(223,0)),('近孔',Task(45,0)),('反向取件',Task(190,0,180))]:
        w,(lo,hi),outcome=evaluate(t)
        print(f'{name}: 腕=({w[0]:.1f},{w[1]:.1f}) mm; 半径区间=[{lo:.1f},{hi:.1f}] mm; {outcome.value}')
