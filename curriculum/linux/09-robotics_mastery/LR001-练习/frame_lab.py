"""Reproduce LR001 using only the Python standard library. All lengths in m."""
from dataclasses import dataclass
from math import cos, sin, radians, hypot, pi

@dataclass(frozen=True)
class Rigid2:
    target: str
    source: str
    yaw: float
    x: float
    y: float

    def vector(self, p):
        c, s = cos(self.yaw), sin(self.yaw)
        return c*p[0]-s*p[1], s*p[0]+c*p[1]

    def point(self, p):
        x, y = self.vector(p)
        return x+self.x, y+self.y

    def inverse(self):
        c,s=cos(self.yaw),sin(self.yaw)
        return Rigid2(self.source,self.target,-self.yaw,
                      -c*self.x-s*self.y,s*self.x-c*self.y)

    def after(self, rhs):
        if self.source != rhs.target:
            raise ValueError(f"Cannot compose {self.source} with {rhs.target}")
        x,y=self.point((rhs.x,rhs.y))
        return Rigid2(self.target,rhs.source,self.yaw+rhs.yaw,x,y)

def error(p, q):
    return hypot(p[0]-q[0],p[1]-q[1])

def main():
    mb=Rigid2('map','base',pi/2,2,1)
    bs=Rigid2('base','sensor',-pi/2,.2,.1)
    ms=mb.after(bs)
    p=1,2
    ref=2.9,3.2  # independent fictional survey, not computed from transforms
    good=ms.point(p)
    flipped=(p[0], -p[1])
    bad=ms.point(flipped)
    # deterministic error bound: triangle inequality plus chord length
    bound=.004+.002+.003+2*(hypot(*p)+hypot(.2,.1))*sin(radians(.4)/2)+2*hypot(*p)*sin(radians(.6)/2)+.005
    assert error(good,ref)<1e-12 and error(bad,ref)>bound
    assert error(ms.inverse().point(good),p)<1e-12
    assert error(ms.inverse().point(bad),flipped)<1e-12
    assert error(bs.point(p),(2.2,-.9))<1e-12
    assert error(ms.vector(p),p)<1e-12
    try:
        bs.after(mb)
    except ValueError:
        pass
    else:
        raise AssertionError('frame mismatch was accepted')
    print('independent reference:',ref)
    for name, v in [('nominal',good),('y flipped',bad)]:
        print(f'{name:10s} map=({v[0]:.3f},{v[1]:.3f}) residual={error(v,ref):.6f} m')
    print(f'upper bound={bound:.6f} m')
    print('PASS: forward chain, independent landmark, round trips, vector, label guard, negative control')
if __name__=='__main__':
    main()
