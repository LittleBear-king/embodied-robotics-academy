"""Paper-only shaft/bore dimensional and signed witness-chain examples."""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import atan, degrees, hypot


HOLE=(Q("20.010"),Q("20.026"))
SHAFT=(Q("19.994"),Q("20.002"))


def diameter_stack(hole=HOLE,shaft=SHAFT):
    h,s=tuple(map(Q,hole)),tuple(map(Q,shaft))
    if min(h[0],s[0])<=0 or h[0]>h[1] or s[0]>s[1]:
        raise ValueError("invalid teaching diameter intervals")
    return h[0]-s[1],h[1]-s[0]


def walls(c,d):
    c,d=Q(c),Q(d)
    if d<=0:
        raise ValueError("nonpositive width")
    return c-d/2,c+d/2


@dataclass(frozen=True)
class Section:
    z_mm: Q
    frame: str
    hole_x: tuple
    hole_y: tuple
    shaft_x: tuple
    shaft_y: tuple


START=Section(Q(0),"J035-paper-A",
              walls(0,"20.018"),walls(0,"20.020"),
              walls(".003","20.000"),walls("-.002","19.998"))
END=Section(Q(40),"J035-paper-A",
            walls(0,"20.016"),walls(0,"20.024"),
            walls(".010","20.002"),walls(".003","20.000"))


def interval_status(lo,hi):
    return "positive_witness" if lo>0 else "negative_witness" if hi<0 else "unresolved_boundary"


def pair_axis(hole, shaft, pad):
    a,b=map(Q,hole)
    c,d=map(Q,shaft)
    if not (a<b and c<d):
        raise ValueError("each pair needs ordered opposing observations")
    dh,ds=b-a,d-c
    off=(c+d-a-b)/2
    gap=(dh-ds)/2
    # Independent direct opposite-wall signed distances, not just bore minus shaft widths.
    left,right=c-a,b-d
    assert min(left,right)==gap-abs(off)
    lo,hi=min(left,right)-2*pad,min(left,right)+2*pad
    return {"hole_width_mm":dh,"shaft_width_mm":ds,"center_offset_mm":off,
            "concentric_radial_mm":gap,"walls_mm":(left,right),"interval_mm":(lo,hi),
            "status":interval_status(lo,hi)}


def audit(sections=(START,END),pad=Q(".001"),required_frame="J035-paper-A"):
    pad=Q(pad)
    if pad<0 or len(sections)!=2:
        raise ValueError("requires two section records and nonnegative wall error bound")
    a,b=sections
    if a.frame!=required_frame or b.frame!=required_frame or b.z_mm<=a.z_mm:
        raise ValueError("shared frame and distinct ordered section references required")
    output=[]
    for row in sections:
        output.append(tuple(pair_axis(h,s,pad) for h,s in ((row.hole_x,row.shaft_x),(row.hole_y,row.shaft_y))))
    da,db=[[item["center_offset_mm"] for item in section] for section in output]
    gradient=tuple((y-x)/(b.z_mm-a.z_mm) for x,y in zip(da,db))
    return {"sections":output,"relative_center_gradient":gradient,
            "relative_slope_angle_deg":degrees(atan(hypot(*gradient))),
            "scope":"four projected witness pairs only; not cylindricity or assembly release"}


if __name__ == "__main__":
    print("synthetic diametral stack [mm]",tuple(map(float,diameter_stack())))
    out=audit()
    for sect in out["sections"]:
        print(sect)
    print("relative center gradient",out["relative_center_gradient"], "tilt [deg]",out["relative_slope_angle_deg"])
    print("more uncertainty at end X:", audit(pad=Q(".002"))["sections"][1][0]["status"])
