"""Paper-only operational datum audit with held-out witness points, dimensions in mm."""
from dataclasses import dataclass
from math import atan2, degrees, sqrt


def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(s,v): return tuple(s*x for x in v)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(v): return sqrt(dot(v,v))


def unit(v,minimum=1e-10):
    size=norm(v)
    if size <= minimum:
        raise ValueError("datum feature lacks baseline")
    return mul(1/size,v)


@dataclass(frozen=True)
class Frame:
    origin: tuple
    x: tuple
    y: tuple
    z: tuple
    b_axis: tuple
    b_tilt_deg: float

    def local(self,p):
        d=sub(p,self.origin)
        return tuple(dot(d,axis) for axis in (self.x,self.y,self.z))


def frame(a_samples,b_stations,c_point,normal_hint):
    a,p,q=a_samples
    # A controls z and axial zero. Normal_hint is a dimensionless direction.
    z=unit(cross(unit(sub(p,a)),unit(sub(q,a))),1e-6)
    align=dot(z,unit(normal_hint))
    if abs(align) < .1:
        raise ValueError("orientation witness inconclusive")
    if align < 0:
        z=mul(-1,z)
    b0,b1=b_stations
    vb=unit(sub(b1,b0),1e-6)
    axial=dot(vb,z)
    if abs(axial) < 1e-6:
        raise ValueError("B axis does not locate an intersection stably")
    if axial < 0:
        vb=mul(-1,vb)
        axial=-axial
    origin=add(b0,mul(dot(sub(a,b0),z)/axial,vb))
    v=sub(c_point,origin)
    x=unit(sub(v,mul(dot(v,z),z)),.1)
    y=unit(cross(z,x))
    delta=degrees(atan2(norm(cross(z,vb)),axial))
    return Frame(origin,x,y,z,vb,delta)


A=((0.,0.,0.),(40.,0.,0.),(0.,30.,0.))
B=((10.04,12.02,5.),(10.12,11.98,25.))
C=(30.02,12.03,0.)
A_HOLDOUT=(40.,30.,.03)
INSTALL=((20.02,22.03,0.),(20.17,2.03,0.))
CLAMP=((0.,0.,2.),(0.,30.,2.))


def inspect(f,a_holdout,install,clamp):
    mount=[f.local(p) for p in install]
    expected=((10.,10.,0.),(10.,-10.,0.))
    close=[norm(sub(p,q)) for p,q in zip(mount,expected)]
    clearance=f.local(a_holdout)[2]
    return {"held_plane_mm":clearance,"plane_screen":abs(clearance)<=.02,
            "tilt_deg":f.b_tilt_deg,"tilt_screen":f.b_tilt_deg<=.2,
            "mount_errors_mm":close,"mount_screen":[e<=.10 for e in close],
            "clamp_span_mm":norm(sub(*clamp))}


if __name__ == "__main__":
    f=frame(A,B,C,(0,0,1))
    print("synthetic mounting origin [mm]",f.origin,"axes",f.x,f.y,f.z)
    print("constrained-frame / independent feature checks:",inspect(f,A_HOLDOUT,INSTALL,CLAMP))
