from argparse import ArgumentParser
import csv
from itertools import product
from pathlib import Path
import sys

DOMAIN=tuple(product(range(6),range(6),range(4)))
PREV=(5,0,2)
TARGET=(6,2)


def forward(a):
    return (a[0]+a[1],a[2])


def costs(a,previous):
    energy=sum(x*x for x in a)
    continuity=None if previous is None else sum((x-y)**2 for x,y in zip(a,previous))
    return continuity,energy


def solve(target,previous,policy,rate=None,valid_history=True,feature="width-opening-v1"):
    if feature!="width-opening-v1": return "wrong-feature",0,0,None
    if target is None or any(x is None for x in target): return "unknown-target",0,0,None
    if len(target)!=2 or any(type(x) is not int for x in target): return "invalid-target",0,0,None
    if policy not in ("continuity","energy","mixed","tie-mixed"): return "unknown-policy",0,0,None
    if rate is not None and (type(rate) is not int or rate<0): return "invalid-step",0,0,None
    if (policy!="energy" or rate is not None) and (previous not in DOMAIN or not valid_history):
        return "unknown-history",0,0,None
    if not valid_history: previous=None
    geometrical=[a for a in DOMAIN if forward(a)==target]
    if not geometrical: return "no-geometrical-solution",0,0,None
    reachable=[a for a in geometrical if rate is None or max(abs(x-y) for x,y in zip(a,previous))<=rate]
    if not reachable: return "no-reachable-solution",len(geometrical),0,None
    def score(a):
        c,e=costs(a,previous)
        if policy=="continuity":return c
        if policy=="energy":return e
        return c+(1 if policy=="mixed" else 4)*e
    best=min(map(score,reachable))
    winners=tuple(a for a in reachable if score(a)==best)
    if len(winners)!=1: return "tied",len(geometrical),len(reachable),None
    return "synthetic-choice",len(geometrical),len(reachable),winners[0]


CASES=(
    ("continuity",TARGET,PREV,"continuity",{},("synthetic-choice",5,5,(5,1,2))),
    ("energy",TARGET,PREV,"energy",{},("synthetic-choice",5,5,(3,3,2))),
    ("balanced",TARGET,PREV,"mixed",{},("synthetic-choice",5,5,(4,2,2))),
    ("weight-tie",TARGET,PREV,"tie-mixed",{},("tied",5,5,None)),
    ("different-history",TARGET,(0,5,2),"continuity",{},("synthetic-choice",5,5,(1,5,2))),
    ("one-step-bound",TARGET,PREV,"energy",{"rate":1},("synthetic-choice",5,1,(5,1,2))),
    ("reachable-with-larger-bound",TARGET,PREV,"energy",{"rate":2},("synthetic-choice",5,2,(4,2,2))),
    ("no-history-continuity",TARGET,None,"continuity",{},("unknown-history",0,0,None)),
    ("stale-history",TARGET,PREV,"continuity",{"valid_history":False},("unknown-history",0,0,None)),
    ("energy-no-history",TARGET,None,"energy",{},("synthetic-choice",5,5,(3,3,2))),
    ("energy-with-bound-needs-history",TARGET,None,"energy",{"rate":1},("unknown-history",0,0,None)),
    ("no-geometry",(11,2),PREV,"energy",{},("no-geometrical-solution",0,0,None)),
    ("no-transition",TARGET,(0,0,0),"energy",{"rate":1},("no-reachable-solution",5,0,None)),
    ("next-from-greedy",(8,2),(5,1,2),"energy",{"rate":1},("no-reachable-solution",3,0,None)),
    ("next-from-balanced",(8,2),(4,2,2),"energy",{"rate":1},("synthetic-choice",3,1,(5,3,2))),
    ("energy-tie",(5,2),PREV,"energy",{},("tied",6,6,None)),
    ("unknown-opening",(6,None),PREV,"energy",{},("unknown-target",0,0,None)),
    ("fractional-contract",(6.5,2),PREV,"energy",{},("invalid-target",0,0,None)),
    ("wrong-feature",TARGET,PREV,"energy",{"feature":"side-depth"},("wrong-feature",0,0,None)),
    ("invalid-step",TARGET,PREV,"energy",{"rate":-1},("invalid-step",0,0,None)),
    ("wrong-policy",TARGET,PREV,"auto",{},("unknown-policy",0,0,None)),
)


def point_chart(candidates):
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="510" height="280" viewBox="0 0 510 280">',
         '<rect width="510" height="280" fill="white"/>',
         '<path d="M50 38V222H468" fill="none" stroke="#555"/>',
         '<text x="58" y="23">Energy proxy (higher up)</text>',
         '<text x="90" y="255">Continuity cost from (5,0,2), increasing to the right</text>']
    for a,c,e,ok in candidates:
        x,y=55+9*c,218-12*(e-21)
        col="#145ca1" if ok else "#717171"
        out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{col}"/>')
        out.append(f'<text x="{x+8}" y="{y-6}">{a[0]},{a[1]},{a[2]}</text>')
    out.append('<text x="55" y="273" font-size="12">Blue: nondominated; grey: dominated. Toy costs only.</text>')
    return "\n".join(out+['</svg>',''])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    d=p.parse_args().new_dir
    checks=[]
    for name,target,prev,policy,extra,exp in CASES:
        seen=solve(target,prev,policy,**extra)
        if seen!=exp: raise RuntimeError((name,seen,exp))
        state,num,reach,chosen=seen
        checks.append((name,target,prev,policy,extra.get("rate","none"),state,num,reach,chosen))
    values=[(a,*costs(a,PREV)) for a in DOMAIN if forward(a)==TARGET]
    candidates=[(a,c,e,not any(u<=c and v<=e and (u<c or v<e) for _,u,v in values))
                for a,c,e in values]
    if [a for a,_,_,ok in candidates if ok]!=[(3,3,2),(4,2,2),(5,1,2)]:
        raise RuntimeError("unexpected Pareto front")
    # Same visible target with different non-observed allocation; explanatory only.
    if forward((5,1,2))!=forward((3,3,2)):
        raise RuntimeError("inverse not ambiguous")
    header=("case","target","previous","policy","max_step","status","same_shape_candidates",
            "eligible_candidates","chosen")
    fmt=lambda r:tuple("unknown" if x is None else x for x in r)
    checks=list(map(fmt,checks))
    if d is not None:
        d.mkdir()
        for name,h,rows in (
            ("checks.csv",header,checks),
            ("candidates.csv",("a","b","c","width","opening","continuity","energy_proxy","pareto"),
             [(*a,*forward(a),c,e,ok) for a,c,e,ok in candidates]),
        ):
            with (d/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*rows])
        with (d/"tradeoff.svg").open("x",encoding="utf-8") as f:
            f.write(point_chart(candidates))
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*checks])


if __name__=="__main__":
    main()
