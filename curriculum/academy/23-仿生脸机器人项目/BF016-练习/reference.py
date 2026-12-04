"""Offline two-dimensional assembly reference, not real servo calibration."""
import json
from fractions import Fraction as F

def check(vector, ref, target, mode, orientation):
    x,y=map(F,vector)
    u,v=map(F,ref)
    if mode!="verified_axial_view":
        return "view_not_verified"
    if not (x or y) or not (u or v):
        return "missing_direction"
    if target not in {"parallel","perpendicular"} or orientation not in {-1,1}:
        return "invalid_contract"
    dot=x*u+y*v
    cross=u*y-v*x
    aligned = dot if target=="parallel" else cross
    residual = cross if target=="parallel" else dot
    if residual:
        return "misaligned"
    if aligned*orientation<=0:
        return "wrong_side"
    return "fixture_match"

def fixture():
    return {
        "parallel_same":check((6,8),(3,4),"parallel","verified_axial_view",1),
        "parallel_reversed":check((-6,-8),(3,4),"parallel","verified_axial_view",1),
        "perpendicular_left":check((-4,3),(3,4),"perpendicular","verified_axial_view",1),
        "oblique":check((-4,2),(3,4),"perpendicular","verified_axial_view",1),
        "perspective":check((-4,3),(3,4),"perpendicular","unspecified_photo",1),
    }

if __name__=="__main__":
    print(json.dumps(fixture(),indent=2,sort_keys=True))
