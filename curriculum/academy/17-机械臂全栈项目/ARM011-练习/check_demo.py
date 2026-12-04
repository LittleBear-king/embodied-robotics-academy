"""Manual architecture table and independently bounded distance tests."""
from itertools import product
import json
from math import isqrt
from pathlib import Path
import sys

def s(x,**kw):
    return dict(state=x,**kw)
P=s("PLANE_MISMATCH")
I=s("RADIAL_INNER")
O=s("RADIAL_OUTER")
Z=s("STROKE_MISMATCH")

def triple(a,b,c,flag=(False,False,False),edge=False,yaw=False):
    f=[s("POINT_WITNESS",boundary=carry) if x is True else x
       for x,carry in zip((a,b,c),flag)]
    if b is True:
        f[1]["stroke_edge"]=edge
    if c is True:
        f[2]["yaw_undetermined_by_position"]=yaw
    return dict(zip(("planar","scara","yaw_elbow"),f))

E={
 "shared_mid":triple(True,True,True),
 "above_plane":triple(P,True,True),
 "above_stroke_only_elbow":triple(P,Z,True),
 "near_above_only_elbow":triple(P,I,True),
 "center_hole":triple(I,I,I),
 "scara_not_elbow":triple(P,True,O,flag=(False,True,False)),
 "overhead_yaw_undetermined":triple(P,I,True,yaw=True),
 "outer_edges":triple(True,True,True,flag=(True,True,True)),
 "scara_stroke_edge":triple(P,True,True,edge=True),
 "below_common_bounds":triple(P,Z,True),
 "wrong_frame":s("FRAME_REJECT"),"pose_not_in_scope":s("POSE_UNCHECKED"),
 "boolean_coordinate":s("INPUT_REJECT"),
}

def good(d):
    whole=isqrt(d)
    return whole>=2 and (whole<8 or whole==8 and d==64)

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r["contract"]!="ARM011-paper-v1" or r["hardware"]!="NOT_RUN" or r["collision"]!="NOT_CHECKED":
        raise ValueError("scope")
    if r["cards"]!=E:
        raise ValueError("manual cards")
    expected=[]
    for x,y,z in product(range(-2,3),range(-2,3),range(-2,5)):
        xyd=x*x+y*y
        options=[]
        if good(xyd):
            if not z:
                options.append("planar")
            if z in {-1,0,1,2,3}:
                options.append("scara")
        if good(xyd+z*z):
            options.append("yaw_elbow")
        expected.append([[x,y,z],options])
    if r["grid"]!=expected:
        raise ValueError("independent grid")
    print("ARM011 PASS: 13 paper cards; 175 integer points; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
