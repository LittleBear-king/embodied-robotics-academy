import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

N=(1,-1,1)
SCORES={"limit":(-1,0,0),"view":(0,-1,0),"balanced":(-1,-1,0)}


def solve(x,y,cap,goal):
    center=(F(2*x-y,3),F(x+y,3),F(2*y-x,3))
    bounds=[tuple(sorted(((-cap-v)/n,(cap-v)/n))) for v,n in zip(center,N)]
    low=max(a for a,b in bounds)
    high=min(b for a,b in bounds)
    if low>high:
        return ["NO_PRIMARY_IN_BOX",None,None,None,None]
    slope=sum(g*n for g,n in zip(SCORES[goal],N))
    alpha=high if slope>0 else low if slope<0 else min(max(F(0),low),high)
    z=[v+alpha*n for v,n in zip(center,N)]
    return ["PRIMARY_EXACT",list(map(str,(low,high))),str(alpha),
            list(map(str,z)),list(map(str,(-z[0],-z[1])))]


def report():
    return {"cards":{name:solve(x,y,cap,goal) for name,x,y,cap,goal in (
            ("limit",1,1,F(1),"limit"),("view",1,1,F(1),"view"),
            ("tie",1,1,F(1),"balanced"),("cap_half",1,1,F(1,2),"view"),
            ("cap_tight",1,1,F(1,3),"limit"),("cap_two_thirds",1,1,F(2,3),"limit"),
            ("zero_target_limit",0,0,F(1),"limit"),("zero_target_flat",0,0,F(1),"balanced"),
            ("asymmetric_target",1,0,F(1),"view"),
            ("clipped_tie",1,1,F(1,2),"balanced"),
          )},
          "grid":[[x,y,str(c),g,solve(x,y,c,g)] for x,y,c,g in itertools.product(
                  range(-2,3),range(-2,3),map(F,("1/3","1/2","2/3","1")),SCORES)],
          "evidence":"SYNTHETIC_ONLY","hardware":"NOT_RUN","collision":"NOT_CHECKED",
          "visibility":"SURROGATE_ONLY","horizon":"LOCAL_LINEAR_MODEL"}


def main():
    p=argparse.ArgumentParser();p.add_argument("--new-dir",type=Path,required=True)
    a=p.parse_args()
    r=report()
    a.new_dir.mkdir(exist_ok=False)
    (a.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
