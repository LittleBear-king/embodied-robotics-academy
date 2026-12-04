"""Planar frame chain with separate Z offsets; units mm/radians."""
from dataclasses import dataclass
from math import cos,sin,pi,isfinite
@dataclass(frozen=True)
class Transform:
    parent: str
    child: str
    yaw: float
    t: tuple
    def __post_init__(self):
        if self.parent==self.child or len(self.t)!=3 or not all(isfinite(v) for v in (*self.t,self.yaw)):
            raise ValueError('invalid transform')
    def rotate(self,p):
        c,s=cos(self.yaw),sin(self.yaw); x,y,z=p
        return (c*x-s*y,s*x+c*y,z)
    def point(self,p):
        return tuple(x+y for x,y in zip(self.rotate(p),self.t))
    def inverse(self):
        r=Transform(self.child,self.parent,-self.yaw,(0,0,0))
        return Transform(r.parent,r.child,r.yaw,r.rotate(tuple(-v for v in self.t)))
    def then_child(self,other):
        if self.child!=other.parent:
            raise ValueError('disconnected or reversed chain')
        return Transform(self.parent,other.child,self.yaw+other.yaw,self.point(other.t))

def fixture():
    return Transform('table','plate',pi/2,(100,50,8)), Transform('plate','shoulder',0,(30,10,32))

if __name__=='__main__':
    a,b=fixture(); c=a.then_child(b)
    print('shoulder in table:',c.point((0,0,0)))
    p=(90,100,12)
    print('target in shoulder:',tuple(round(v,6) for v in c.inverse().point(p)))
    print('table +X as shoulder direction:',tuple(round(v,6) for v in c.inverse().rotate((1,0,0))))
