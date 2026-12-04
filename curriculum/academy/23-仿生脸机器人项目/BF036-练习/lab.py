"""Fictional local two-axis fit. No real device, action, or external interfaces."""
import argparse
import csv
from fractions import Fraction as F
from pathlib import Path

CASES={
 "coupled":((2,1,1,2), "current", (3,0), False),
 "diagonal":((2,0,0,1), "current", (2,1), False),
 "near-parallel":((10,10,10,11), "current", (1,0), False),
 "singular":((1,2,2,4), "current", (1,0), False),
 "missing":((2,1,1,2), "missing-second", (3,0), False),
 "old-reference":((2,1,1,2), "old", (3,0), False),
 "outside":((2,1,1,2), "current", (9,0), False),
 "interaction":((2,1,1,2), "current", (3,0), True),
 "condition-edge":((8,0,0,1), "current", (0,1), False),
}
Z=(4,-5)
LIMIT=8

def observe(mat,u,v,interaction=False):
    a,b,c,d=mat
    return Z[0]+a*u+b*v+(u*v if interaction else 0), Z[1]+c*u+d*v

def fit(observations):
    an,ap,bn,bp=observations
    return ((ap[0]-an[0])/2, (bp[0]-bn[0])/2, (ap[1]-an[1])/2, (bp[1]-bn[1])/2)

def vec(u):
    return ";".join(map(str,u))

def make():
    sources=[]; summaries=[]
    for case,(mat,scope,goal,interaction) in CASES.items():
        points=[(-1,0),(1,0),(0,-1),(0,1),(0,0)]
        samples=[]
        for u,v in points:
            xy=None if scope=="missing-second" and v else observe(mat,F(u),F(v),interaction)
            sources.append((case,u,v,*(xy or ("","")),scope))
            samples.append(xy)
        if scope=="old" or any(x is None for x in samples):
            summaries.append((case,vec(goal),"","","","","","unqualified" if scope=="old" else "missing-evidence",0))
            continue
        a,b,c,d=fit(samples[:4]); det=a*d-b*c
        shown=vec((a,b,c,d))
        if det==0:
            summaries.append((case,vec(goal),shown,det,"","","","singular",0))
            continue
        norm=max(abs(a)+abs(b),abs(c)+abs(d))
        cond=norm*max(abs(d)+abs(b),abs(c)+abs(a))/abs(det)
        if cond>LIMIT:
            summaries.append((case,vec(goal),shown,det,cond,"","","condition-blocked",0))
            continue
        x,y=goal
        u,v=(d*x-b*y)/det,(-c*x+a*y)/det
        if max(abs(u),abs(v))>2:
            summaries.append((case,vec(goal),shown,det,cond,vec((u,v)),"","outside-local-model",0))
            continue
        y0,y1=observe(mat,u,v,interaction)
        residual=(y0-samples[4][0]-x,y1-samples[4][1]-y)
        summaries.append((case,vec(goal),shown,det,cond,vec((u,v)),vec(residual),
                          "paper-only" if residual==(0,0) else "failed-holdout",0))
    return sources,summaries

def export(d):
    d.mkdir(exist_ok=False)
    x,y=make()
    for name,head,rows in (
        ("anchors",("case","u","v","observed_x","observed_y","scope"),x),
        ("verdicts",("case","target_delta","matrix","det","condition_inf","paper_solution","holdout_residual","state","effects"),y),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(head);w.writerows(rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF036: nine fictional cases, exact two-axis matrices, no hardware.")
