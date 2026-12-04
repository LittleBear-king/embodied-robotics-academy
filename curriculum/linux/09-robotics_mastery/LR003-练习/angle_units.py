import argparse
import itertools
import json
import math
from fractions import Fraction as Q


def require(condition, name):
    if not condition:
        raise ValueError(name)


def turns(value, unit):
    require(type(value) in (int, Q), "exact numeric input required")
    require(unit in ("deg", "pi-rad", "turn"), "unknown unit")
    return Q(value) / {"deg": 360, "pi-rad": 2, "turn": 1}[unit]


def wrap(delta):
    return (delta+Q(1,2))%1-Q(1,2)


def rotate(q, p):
    theta = float(q)*math.tau
    c,s = math.cos(theta),math.sin(theta)
    x,y = p
    return c*x-s*y,s*x+c*y


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b))


def minus(a,b):
    return tuple(x-y for x,y in zip(a,b))


def close(a,b):
    return max(map(abs,minus(a,b))) < 1e-9


def run():
    sb=turns(90,"deg")
    bm=turns(Q(-1,6),"pi-rad")
    t,u,p=(1,0),(2,1),(2,0)
    pb=plus(rotate(sb,p),t)
    pm=plus(rotate(bm,pb),u)
    direct=plus(rotate(bm+sb,p),plus(rotate(bm,t),u))
    back=rotate(-sb,minus(rotate(-bm,minus(pm,u)),t))
    exact_map=(3+math.sqrt(3)/2,Q(1,2)+math.sqrt(3))
    require(sb==Q(1,4) and bm==Q(-1,12) and bm+sb==Q(1,6),"unit anchor")
    require(close(pb,(1,2)) and close(pm,exact_map),"geometric anchor")
    require(close(pm,direct) and close(back,p),"closure")
    c=math.cos(90.0)
    require(abs(c)>0.4 and abs(math.sin(90.0)-1)>0.1,"wrong-unit witness")
    diff=turns(-179,"deg")-turns(179,"deg")
    require(diff*360==-358 and wrap(diff)*360==2 and wrap(Q(1,2))==Q(-1,2),"wrap")
    require(rotate(Q(0),(1,0))==rotate(turns(0,"deg"),(1,0)),"zero is weak")
    count=0
    for deg,k in itertools.product(range(-720,721,15),range(-2,3)):
        d=turns(deg,"deg")
        r=turns(Q(deg,180),"pi-rad")
        require(d==r and wrap(d+k)==wrap(d),"equivalent unit or period")
        require(Q(-1,2)<=wrap(d)<Q(1,2),"interval")
        count+=1
    for value,unit in ((90,"degrees?"),(True,"deg"),(3.14,"pi-rad")):
        try:
            turns(value,unit)
        except ValueError:
            pass
        else:
            raise ValueError("missing rejection")
    return {"angle_turn":[str(x) for x in (sb,bm,bm+sb)],
            "body":[f"{x:.9f}" for x in pb],
            "map":[f"{x:.9f}" for x in pm],
            "raw_deg":str(diff*360),"principal_deg":str(wrap(diff)*360),
            "half_turn":str(wrap(Q(1,2))), "grid":count, "rejects":3,
            "tolerance_m":1e-9,"wrong_unit_rejected":True,"real_motion":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true",required=True)
    parser.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
