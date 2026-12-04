import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

PARAMS=(F(1),F(1,2),F(1,4),F(1,8),F(1,16),F(1,32),F(0))
CAP=F(1,10)


def analyze(a,b,t,vx,vy,cap):
    c=(1-t*t)/(1+t*t); s=2*t/(1+t*t)
    if not s:
        if vx:
            return ["NO_DIRECTION",None,None,None]
        # q2=0 in this finite tangent-half-angle parameter family.
        return ["FEASIBLE_NONUNIQUE" if abs(vy)<=(a+2*b)*cap else "CAP_BLOCKED_NONUNIQUE",
                None,None,None]
    det=a*b*s
    q1=F(b*c*vx+b*s*vy,det)
    q2=F(-(a+b*c)*vx-b*s*vy,det)
    peak=max(abs(q1),abs(q2))
    label="WITHIN_CAP" if peak<=cap else "EXCEEDS_CAP"
    return [label,[str(q1),str(q2)],str(peak),str(cap/peak) if peak else None]


def report():
    return {
        "cards":{name:analyze(40,30,t,vx,vy,cap) for name,t,vx,vy,cap in (
           ("lateral_open",F(1),1,0,CAP),
           ("lateral_middle",F(1,4),1,0,CAP),
           ("lateral_narrow",F(1,8),1,0,CAP),
           ("lateral_near",F(1,32),1,0,CAP),
           ("lateral_mirror",F(-1,8),1,0,CAP),
           ("vertical_near",F(1,32),0,1,CAP),
           ("horizontal_singular",F(0),1,0,CAP),
           ("vertical_at",F(0),0,1,CAP),
           ("vertical_at_cap",F(0),0,10,CAP),
           ("vertical_at_over",F(0),0,11,CAP),
           ("zero",F(1,8),0,0,CAP),
        )},
        "grid":[[a,b,str(t),vx,vy,str(cap),analyze(a,b,t,vx,vy,cap)]
            for (a,b),t,(vx,vy),cap in itertools.product(
            ((40,30),(20,20)),(-F(1,4),F(0),F(1,4),F(1,16)),
            ((1,0),(0,1),(-1,0),(1,1),(0,0),(0,10)),(CAP,F(1,20)))],
        "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","finite_move":"NOT_SOLVED",
        "pose_millimeters_per_second":"MATH_TARGET_ONLY"
    }


def graph():
    rows=[]
    for t in PARAMS:
        data=analyze(40,30,t,1,0,CAP)
        if data[2] is not None:
            x=F(data[2])
            # Only for display. The JSON retains the exact value.
            bar="#"*min(38,int(x*50+F(1,2)))
            rows.append(f"{str(t):>4} | {float(x):.6f} | {bar}")
        else:
            rows.append(f"{str(t):>4} | no direction | --")
    return ("Synthetic instantaneous x speed 1 mm/s, y speed 0 mm/s\n"
            "t=tan(q2/2); peak absolute rate rad/s; one # about 0.02 rad/s\n"
            "paper cap 0.1 rad/s (~5 #), not device data\n" + "\n".join(rows)+"\n")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    r=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    (args.new_dir/"chart.txt").write_text(graph())


if __name__=="__main__":
    main()
