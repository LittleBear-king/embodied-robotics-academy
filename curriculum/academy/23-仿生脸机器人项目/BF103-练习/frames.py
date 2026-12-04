"""Offline frame contract. R[target,source] multiplies a column vector in source."""
from math import sin,cos,radians,atan2,degrees
from dataclasses import dataclass
def mv(r,v): return tuple(sum(a*b for a,b in zip(row,v)) for row in r)
def tr(r): return tuple(zip(*r))
def mm(a,b): return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in tr(b)) for row in a)
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def neg(a): return tuple(-x for x in a)
def rz(d):
    c,s=cos(radians(d)),sin(radians(d));return ((c,-s,0),(s,c,0),(0,0,1))
I=((1,0,0),(0,1,0),(0,0,1))
RO=((0,0,1),(-1,0,0),(0,-1,0))
@dataclass(frozen=True)
class Pose:
    target:str; source:str; r:tuple; t:tuple
    def point(self,p): return add(mv(self.r,p),self.t)
    def direction(self,v): return mv(self.r,v)
    def inverse(self): return Pose(self.source,self.target,tr(self.r),mv(tr(self.r),neg(self.t)))
    def compose(self,b):
        if self.source!=b.target: raise ValueError('frame mismatch')
        return Pose(self.target,b.source,mm(self.r,b.r),self.point(b.t))
def lift(u,v,z):
    if z<=0: raise ValueError('axial depth must be positive')
    return ((u-320)*z/400,(v-240)*z/400,z)
def chain(yaw_deg):
    return Pose('base','neck',rz(yaw_deg),(0,0,0.20)).compose(Pose('neck','optical',RO,(0.03,0,0.05)))
def demo():
    p=lift(400,240,1)
    good=chain(0); wrong=Pose('base','optical',tr(good.r),good.t)
    for name,h in [('expected',good),('transpose_bug',wrong),('yaw30',chain(30))]:
        a=h.point(p);print(name,*(f'{x:.4f}' for x in a),'yaw_deg',f'{degrees(atan2(a[1],a[0])):.3f}')
if __name__=='__main__':demo()
