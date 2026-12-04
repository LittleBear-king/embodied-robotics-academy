"""Fictional planar hinge statics only; no commands and no real dimensions."""
import json
from fractions import Fraction as F

def product(a,b):
    x,y=map(F,a); u,v=map(F,b)
    return x*v-y*u

def compare(hole,direction,delta_angle,required_moment):
    x,y=map(F,direction)
    if x*x+y*y!=1:
        raise ValueError("load direction must be a unit vector")
    arm=product(hole,(x,y))
    if arm==0:
        return {"state":"dead_center","arm":arm}
    force=F(required_moment)/arm
    if force<0:
        return {"state":"would_need_push","arm":arm}
    return {"state":"paper_candidate","arm":arm,"force":force,
            "stroke":arm*F(delta_angle)}

def sample():
    return {k:compare(v,(0,1),F(1,5),8) for k,v in {
        "inner":(2,7),"outer":(4,7),"dead":(0,7),"wrong_side":(-4,7)
    }.items()}

if __name__=="__main__":
    print(json.dumps(sample(),sort_keys=True,indent=2,default=str))
