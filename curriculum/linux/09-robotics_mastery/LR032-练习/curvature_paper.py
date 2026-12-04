"""LR032 exact paper curvature and limit witnesses, no real systems."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json

L=F(2,5)
R=F(1,10)
MAX=F(5)


def require(ok,why):
    if not ok:
        raise ValueError(why)


def spec(v,w):
    if v is None or w is None:
        return "unknown",None,None,None
    if not v:
        return ("in_place",F(0),None,None) if w else ("stopped",None,None,None)
    if not w:
        return "straight",None,F(0),F(0)
    return "arc",v/w,w/v,w/abs(v)


def wheel_arcs(v,w):
    # Signed distances for a one-second hold, with wheel-axis geometry.
    ua=v-w*L/2
    ub=v+w*L/2
    return ua,ub


def other_geometry(dl,dr):
    angle=(dr-dl)/L
    travel=dl+(dr-dl)/2
    if not travel:
        return ("in_place",F(0),None,None) if angle else ("stopped",None,None,None)
    if not angle:
        return "straight",None,F(0),F(0)
    center=dl/angle+L/2
    # det(p',p'') with initial heading (1,0) and constant v.
    tangent=(travel,F(0))
    accel=(F(0),travel*angle)
    determinant=tangent[0]*accel[1]-tangent[1]*accel[0]
    return "arc",center,1/center,determinant/abs(travel)**3


def body_from_wheels(wl,wr):
    a,b=R*wl,R*wr
    return (a+b)/2,(b-a)/L


def feasible(dl,dr):
    return max(abs(dl),abs(dr))<=R*MAX


def indexed_formula(v,k):
    return abs(v)*(1+L*abs(k)/2)<=R*MAX


def ratio_box(numer,denom):
    lo,hi=denom
    if lo<=0<=hi:
        return "denominator_not_separated",None
    all_four=[F(p,q) for p,q in product(numer,denom)]
    return "finite",(min(all_four),max(all_four))


def report():
    V,T=F(2,5),F(1)
    clockwise=spec(V,-T)
    reverse=spec(-V,T)
    base=spec(V,T)
    require(base==("arc",F(2,5),F(5,2),F(5,2)) and
            reverse==("arc",F(-2,5),F(-5,2),F(5,2)),"sign")
    require(spec(-V,-T)[1]==base[1] and clockwise[1]==-base[1],"circle side")
    require(spec(F(0),T)==("in_place",0,None,None),"no tangent")
    require(spec(F(0),F(0))[0]=="stopped" and spec(None,T)[0]=="unknown","states")
    original=wheel_arcs(V,T)
    require(not feasible(*original),"over limit")
    scaled=body_from_wheels(F(5,3),F(5))
    clipped=body_from_wheels(F(2),F(5))
    require(spec(*scaled)[2]==F(5,2) and spec(*clipped)[1]==F(7,15),"limiter")
    require(F(2,L)*(R*MAX/V-1)==F(5,4),"curvature cap")
    near={"k":ratio_box((F(-1,100),F(1,100)),(V,V)),
          "r":ratio_box((V,V),(F(-1,100),F(1,100))),
          "arc_limits":ratio_box((F(4,5),F(6,5)),(F(3,10),F(1,2)))}
    require(near=={"k":("finite",(F(-1,40),F(1,40))),
                   "r":("denominator_not_separated",None),
                   "arc_limits":("finite",(F(8,5),F(4)))},
            "intervals")
    center=base[1]
    radius_squared=F(3,10)**2+center**2
    require(radius_squared==F(1,4),"other point")
    # Independent circle: three fixed exact points, no calls to spec.
    points=[(F(0),F(0)),(F(2,5),F(2,5)),(F(0),F(4,5))]
    known_circle=F(0),(points[0][1]+points[2][1])/2
    require(all(sum((x-y)**2 for x,y in zip(p,known_circle))==F(4,25) for p in points),
            "perpendicular bisector witness")
    count=bounded=0
    for i,j in product(range(-8,9),range(-8,9)):
        v,w=F(i,10),F(j,4)
        dl,dr=wheel_arcs(v,w)
        got=spec(v,w)
        require(got==other_geometry(dl,dr),"two geometry paths")
        count+=1
        if v:
            require(indexed_formula(v,got[2])==feasible(dl,dr),"boundary equivalence")
            bounded+=1
    require((count,bounded)==(289,272),"enumeration size")
    timeline=[(0,"request",base),(10,"over_limit_scaled_candidate",spec(*scaled)),
              (20,"ack_only",spec(None,None)),(45,"paired_synthetic_estimate",spec(*scaled))]
    return {"base":base,"reverse":reverse,"straight":spec(V,F(0)),
            "spin":spec(F(0),T),"stopped":spec(F(0),F(0)),"ranges":near,
            "scaled":spec(*scaled),"clipped":spec(*clipped),"timeline":timeline,
            "reference_point_r2":radius_squared,"geometry_checks":count,"limit_checks":bounded}


def main():
    p=ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),default=str,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
