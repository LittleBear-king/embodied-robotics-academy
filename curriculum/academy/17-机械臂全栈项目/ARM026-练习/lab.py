import argparse
import itertools
import json
from pathlib import Path

U=((1,0),(0,1),(-1,0),(0,-1))
TOOLS={"A":((2,1),0),"B":((2,1),1),"C":((1,2),0),"Z":((0,0),0)}


def rotate(k,p):
    c,s=U[k%4]
    x,y=p
    return c*x-s*y,s*x+c*y


def add(p,q):
    return tuple(x+y for x,y in zip(p,q))


def state(j1,j2,j3,tool):
    if tool not in TOOLS:
        return ["UNKNOWN_TOOL"]
    offset,angle=TOOLS[tool]
    elbow=rotate(j1,(4,0))
    flange=add(elbow,rotate(j1+j2,(3,0)))
    k=j1+j2+j3
    tip=add(flange,rotate(k,offset))
    u=rotate(k,(1,0))
    v=rotate(k+angle,(1,0))
    mark=add(tip,rotate(k+angle,(2,1)))
    return [list(p) for p in (elbow,flange,u,tip,v,mark)]


def report():
    return {"cards":{name:state(*given) for name,given in {
               "seed":(1,3,0,"A"),"wrist":(1,3,1,"A"),
               "orientation_only":(1,3,1,"B"),"changed_offset":(1,3,1,"C"),
               "zero_offset":(1,3,1,"Z"),"zero_all":(0,0,0,"A"),
               "wrapped":(5,-1,-3,"A"),"missing":(1,3,1,"?"),
           }.items()},
           "grid":[[a,b,c,tool,state(a,b,c,tool)] for a,b,c,tool in
                   itertools.product(range(4),range(4),range(4),TOOLS)],
           "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","collision":"NOT_CHECKED",
           "tool_mounting":"NOT_VALIDATED","units":"PAPER_LENGTH"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    r=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
