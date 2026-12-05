from fractions import Fraction as F
from pathlib import Path
import json


def trig(t):
    return 2*t/(1+t*t),(1-t*t)/(1+t*t)


def maximum(a,b,lo,hi):
    s0=0 if lo<=0<=hi else min(abs(lo),abs(hi))
    s1=max(abs(lo),abs(hi))
    s,c=trig(F(s0))
    u,v=trig(F(s1))
    if a*c>=b*s and a*v<=b*u:
        return a*a+b*b,"contained stationary angle"
    return max(a*s+b*c,a*u+b*v)**2,"endpoint"


def evaluate(card):
    def number(key):
        return None if card[key] is None else F(card[key])
    x,y,R,t,aim,a,b,W=[number(k) for k in ("x","y","pos","end","aim","a","b","W")]
    for value in (R,W):
        if value is not None and value<0:
            raise ValueError("negative synthetic margin")
    for value in (a,b):
        if value is not None and value<=0:
            raise ValueError("nonpositive synthetic rectangle")
    if (t is not None and abs(t)>1) or (aim is not None and not 0<=aim<=1):
        raise ValueError("outside synthetic angle domain")
    pos=None if None in (x,y,R) else x*x+y*y<=R*R
    angle=None if None in (t,aim) else abs(t)<=aim
    swept,peak,location=None,None,None
    if card["span"] is not None:
        lo,hi=map(F,card["span"])
        if not -1<=lo<=hi<=1 or (t is not None and not lo<=t<=hi):
            raise ValueError("inconsistent synthetic angle segment")
        if None not in (y,a,b,W):
            peak,location=maximum(a,b,lo,hi)
            free=W-abs(y)
            swept=free>=0 and free*free>=peak
    return dict(position=pos,angle=angle,swept=swept,
                max_radius_sq=None if peak is None else str(peak),where=location)


if __name__=="__main__":
    cards=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps({c["id"]:evaluate(c) for c in cards},sort_keys=True))
