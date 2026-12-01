"""Ideal signed three-dimensional output support wrench, synthetic only."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import hypot


def vec(items):
    return tuple(map(Q,items))


def cross(p,f):
    x,y,z = p
    fx,fy,fz = f
    return (y*fz-z*fy,z*fx-x*fz,x*fy-y*fx)


def add(*v):
    return tuple(map(sum,zip(*v)))


def difference(p,o):
    return tuple(a-b for a,b in zip(p,o))


@dataclass(frozen=True)
class Case:
    a: Q
    b: Q
    location: tuple
    force: tuple
    couple: tuple
    locating: str = "A"


@dataclass(frozen=True)
class Result:
    ra: tuple
    rb: tuple
    drive_couple: tuple


def solve(case):
    a,b=Q(case.a),Q(case.b)
    if a>=b or case.locating not in {"A","B"}:
        raise ValueError("distinct supports and one explicit axial locating role required")
    p,f,m = map(vec,(case.location,case.force,case.couple))
    fx,fy,fz=f
    mx,my,mz=add(cross(difference(p,(a,0,0)),f),m)
    dy=b-a
    by,bz = -mz/dy, my/dy
    ax = -fx if case.locating=="A" else Q(0)
    bx = -fx-ax
    return Result((ax,-fy-by,-fz-bz),(bx,by,bz),(-mx,Q(0),Q(0)))


def balance(case,result,origin):
    """Independent component residual using all external actions and physical pivot."""
    p,f,m,o = map(vec,(case.location,case.force,case.couple,origin))
    actions=((p,f),((Q(case.a),0,0),result.ra),((Q(case.b),0,0),result.rb))
    # Expanded component equations, not the solver's A pivot or cross routine.
    sums=[Q(0)]*3
    moments=list(add(m,result.drive_couple))
    for ((px,py,pz),(fx,fy,fz)) in actions:
        x,y,z=px-o[0],py-o[1],pz-o[2]
        sums[0]+=fx; sums[1]+=fy; sums[2]+=fz
        moments[0]+=y*fz-z*fy
        moments[1]+=z*fx-x*fz
        moments[2]+=x*fy-y*fx
    return tuple(sums),tuple(moments)


COMMON = ((".085",".008","-.010"),(-120,-250,180),(".9",".4","-.7"))
NARROW = Case(0,Q(".060"),*COMMON)
WIDE = Case(0,Q(".090"),*COMMON)


if __name__ == "__main__":
    for c in (NARROW,WIDE):
        r=solve(c)
        print("centers [m]",float(c.a),float(c.b),
              "A [N]",tuple(map(float,r.ra)),"B [N]",tuple(map(float,r.rb)),
              "housing-side torsion path [Nm]",tuple(map(float,r.drive_couple)),
              "transverse norms [N]",hypot(*r.ra[1:]),hypot(*r.rb[1:]))
        print("off-axis origin residual", balance(c,r,(".02","-.05",".12")))
