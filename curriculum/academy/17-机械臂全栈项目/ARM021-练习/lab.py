import argparse
import json
from fractions import Fraction as F
from pathlib import Path

ANGLES={"e":(1,0),"n":(0,1),"w":(-1,0),"s":(0,-1),"p":(F(3,5),F(4,5)),
        "m":(F(3,5),F(-4,5))}
MODELS=((4,3),(1,2),(5,5))


def forward(q,r,a,b):
    if min(a,b)<=0:
        return ["INVALID_LENGTH"]
    if q not in ANGLES or r not in ANGLES:
        return ["UNKNOWN_ANGLE"]
    c,s=ANGLES[q]
    u,v=ANGLES[r]
    dx,dy=c*u-s*v,s*u+c*v
    elbow=a*c,a*s
    tip=elbow[0]+b*dx,elbow[1]+b*dy
    return [[str(i) for i in point] for point in (elbow,tip,(dx,dy))]


def report():
    cards={
        "zero":forward("e","e",4,3),
        "left_return":forward("n","s",4,3),
        "elbow_only":forward("e","n",4,3),
        "double_left":forward("n","n",4,3),
        "folded":forward("e","w",4,3),
        "right_return":forward("s","n",4,3),
        "non_axis":forward("p","n",4,3),
        "cancel":forward("p","m",4,3),
        "coincident_tip":forward("e","w",5,5),
        "missing":forward("n","?",4,3),
        "invalid_length":forward("n","s",4,0),
    }
    grid=[[q,r,a,b,forward(q,r,a,b)] for a,b in MODELS for q in ANGLES for r in ANGLES]
    return {"cards":cards,"grid":grid,"evidence":"SYNTHETIC_ONLY",
            "hardware":"NOT_RUN","collision":"NOT_CHECKED","dynamics":"NOT_CHECKED"}


def main():
    p=argparse.ArgumentParser(); p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    r=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
