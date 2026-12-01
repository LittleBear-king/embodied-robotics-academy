"""Synthetic adapter plate/rotor pose and local planar witnesses only."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import hypot, sqrt


def vec(v): return tuple(map(Q, v))
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))


def rotate(v,k):
    x,y=v
    return ((x,y),(-y,x),(-x,-y),(y,-x))[k%4]


LAYOUT={ "A":(-12,-8), "B":(12,-8), "C":(12,8), "D":(-12,8) }
POSE=(100,50)
TAG=(100,55)
STUD_R=Q("2.0")


@dataclass(frozen=True)
class Hole:
    identity: str
    center: tuple
    radius_mm: Q
    represented_edge_center_dist_mm: Q | None
    reference: str


def make():
    diffs=((Q(".03"),0),(Q(".18"),0),(Q(".28"),0),(0,Q(".04")))
    return tuple(Hole(identity,add(POSE,rotate(add(p,d),1)),Q("2.2"),
                      Q("2.65") if identity=="D" else Q(4),"plate-paper-v1")
                 for (identity,p),d in zip(LAYOUT.items(),diffs))


def locate(pilot,key):
    ray=sub(vec(key),vec(pilot))
    hits=[i for i in range(4) if rotate((Q(5),0),i)==ray]
    if len(hits)!=1:
        raise ValueError("independent clock witness missing or inconsistent")
    return vec(pilot),hits[0]


def bound(value,radius):
    lo,hi=value-radius,value+radius
    return (lo,hi,"positive_witness" if lo>0 else "negative_witness" if hi<0 else "unresolved")


def guarded_circle(delta,distance_sq,error):
    lo,hi = delta-error,delta+error
    if lo>0 and distance_sq<lo**2:
        state="positive_witness"
    elif hi<0 or distance_sq>hi**2:
        state="negative_witness"
    else:
        state="unresolved"
    distance=sqrt(distance_sq)
    return (float(lo)-distance,float(hi)-distance,state)


def audit(holes,pilot=POSE,key=TAG,align_error=".03",edge_error=".04",edge_req=Q(".60")):
    align_error,edge_error,edge_req=map(Q,(align_error,edge_error,edge_req))
    if min(align_error,edge_error,edge_req)<0:
        raise ValueError("ranges must be nonnegative")
    identities=[item.identity for item in holes]
    if set(identities)!=LAYOUT.keys() or len(identities)!=len(set(identities)):
        raise ValueError("each intended hole must have one matched stock identity")
    p,k=locate(pilot,key)
    rows={}
    for h in holes:
        if h.reference!="plate-paper-v1" or h.radius_mm<=0:
            raise ValueError("different reference or nonpositive aperture radius")
        local=rotate(sub(vec(h.center),p),-k)
        dx,dy=sub(local,LAYOUT[h.identity])
        miss=hypot(dx,dy)
        m=float(h.radius_mm-STUD_R)-miss
        edge=None
        if h.represented_edge_center_dist_mm is not None:
            if h.represented_edge_center_dist_mm<=0:
                raise ValueError("nonpositive edge distance")
            edge=bound(h.represented_edge_center_dist_mm-h.radius_mm-edge_req,edge_error)
        rows[h.identity]={"residual_mm":(dx,dy),"radial_witness_mm":m,
                            "registration_guard":guarded_circle(h.radius_mm-STUD_R,dx*dx+dy*dy,align_error),"ligament_guard":edge}
    return k,rows


if __name__=="__main__":
    print("SYNTHETIC FLAT POSE WITH INDEPENDENT WITNESS")
    print(audit(make()))
