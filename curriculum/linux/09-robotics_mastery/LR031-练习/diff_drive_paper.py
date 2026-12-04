"""LR031 paper differential drive only. No real time, ROS, networks or devices."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json

R=F(1,10)
L=F(2,5)
MAX=5


def require(ok,why):
    if not ok:
        raise ValueError(why)


def body(l,r,rl=R,rr=R,sep=L):
    a,b=l*rl,r*rr
    return (a+b)/2,(b-a)/sep


def wheels(v,w):
    return (v-w*L/2)/R,(v+w*L/2)/R


def integrated_wheels(l,r,t):
    wl,wr=l*t*R,r*t*R
    displacement=(wl+wr)/2
    heading=(wr-wl)/L
    return displacement/t,heading/t


def wheel_feasible(l,r):
    return max(abs(l),abs(r))<=MAX


def body_feasible(v,w):
    return abs(v)+abs(w*L/2)<=MAX*R


def relative_endpoint_quarter(v,w):
    radius=v/w
    # Center at (0,radius), initial radius vector (0,-radius).
    # Rotate that radius vector by positive 90 degrees: (radius,0).
    return radius,radius


def feedback(left,right):
    # Inputs are synthetic tagged tuples (rate, lower event ms, upper event ms).
    if left is None or right is None:
        return "unknown_no_feedback",None
    al,lo0,hi0=left
    ar,lo1,hi1=right
    if lo0>hi0 or lo1>hi1:
        return "invalid_interval",None
    if max(lo0,lo1)>min(hi0,hi1):
        return "unknown_unpaired",None
    if (lo0,hi0)!=(lo1,hi1):
        return "unknown_window_not_equal",None
    return "conditional_kinematic_estimate",body(al,ar)


def report():
    raw=wheels(F(2,5),F(1))
    require(raw==(2,6),"command")
    scale=F(MAX,max(map(abs,raw)))
    ratio=tuple(q*scale for q in raw)
    clipped=tuple(max(-MAX,min(MAX,q)) for q in raw)
    u=body(*ratio)
    v=body(*clipped)
    require(u==(F(1,3),F(5,6)) and v==(F(7,20),F(3,4)),"different limiter")
    require(not wheel_feasible(*raw) and all(wheel_feasible(*x) for x in (ratio,clipped)),
            "one overspeed")
    require(u[0]/u[1]==F(2,5) and v[0]/v[1]==F(7,15),"curvature proxy")
    geo=relative_endpoint_quarter(*body(*raw))
    # Independent integration at theta=pi/2 using exact sin=1, cos=0.
    rv,rw=body(*raw)
    integrated=(rv/rw*1,rv/rw*(1-0))
    require(geo==integrated==(F(2,5),F(2,5)),"quarter endpoint")
    require(body(2,6,2*R,2*R,2*L)==(F(4,5),1),"scale ambiguity")
    require(body(-2,2)==(0,1) and body(2,2)==(F(1,5),0),"sign")
    # Tick labels are fictional. No wall-clock sources used.
    line=((0,"request"),(10,"overspeed"),(15,"queued"),(20,"ack_no_speed"),
          (30,"activity_no_wheel_speed"),(45,"end_of_feedback"))
    require(sorted(line)==list(line),"timeline")
    rates=(F(5,3),F(5))
    windows={
        "known":feedback((rates[0],35,45),(rates[1],35,45)),
        "missing":feedback(None,None),
        "nonoverlap":feedback((2,25,30),(6,35,45)),
        "overlap_but_different":feedback((2,30,41),(6,35,45)),
        "reversed":feedback((2,45,30),(6,35,45)),
    }
    require([z[0] for z in windows.values()]==["conditional_kinematic_estimate",
              "unknown_no_feedback","unknown_unpaired","unknown_window_not_equal",
              "invalid_interval"],"status boundary")
    require(windows["known"][1]==u,"paper feedback")
    require(line[3][1]=="ack_no_speed" and windows["missing"][1] is None,"do not impute")
    count=0
    for li,ri,t in product(range(-5,6),range(-5,6),(F(1,4),F(1,2),F(1))):
        l,r=F(li,2),F(ri,2)
        b=body(l,r)
        require(b==integrated_wheels(l,r,t) and wheels(*b)==(l,r),"duration sweep")
        count+=1
    feasibility=0
    for a,b in product(range(-6,7),repeat=2):
        m=F(a,10),F(b,2)
        require(body_feasible(*m)==wheel_feasible(*wheels(*m)),"diamond vs wheels")
        feasibility+=1
    require(count==363 and feasibility==169,"finite scope")
    return {"request_wheels":raw,"limit_scale":scale,"scale_wheels":ratio,
            "scale_body":u,"clip_wheels":clipped,"clip_body":v,"quarter_end":geo,
            "time_line":line,"feedback":windows,"duration_checks":count,
            "feasibility_checks":feasibility,
            "same_totals_different_order_endpoints":[(1,0),(0,1)]}


def main():
    p=ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),sort_keys=True,default=str,separators=(",",":")))


if __name__=="__main__":
    main()
