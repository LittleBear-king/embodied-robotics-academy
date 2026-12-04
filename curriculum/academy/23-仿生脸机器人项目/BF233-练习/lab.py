from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path
import csv
import sys

AXES=("channel-11","channel-22","channel-35")
FEATURES=("left-x","right-x","lower-y")
BASE=(-20,20,-3)
PROFILES=((-6,1,0),(-1,6,0),(-1,1,-5))
KEYS=(0,20,40)


@dataclass(frozen=True)
class Replay:
    label: str
    commands: tuple
    observations: tuple
    times: tuple = KEYS
    frame: str = "head-synthetic-v1"
    features: tuple = FEATURES


def sample(axis,profile):
    i=AXES.index(axis)
    commands=tuple(tuple(q if j==i else 0 for j in range(3)) for q in (0,1,-1))
    obs=tuple(tuple(b+q*x for b,x in zip(BASE,profile)) for q in (0,1,-1))
    return Replay(axis,commands,obs)


CASES=[]
for a,g in zip(AXES,PROFILES):
    CASES.append((f"valid-{a}",sample(a,g),"matched"))
left,right,lower=(r for _,r,_ in CASES)
mirrored=tuple((-r, -l, y) for l,r,y in left.observations)
CASES += [
    ("mirror-relabel",replace(left,observations=mirrored),"other-profile"),
    ("swapped-number",replace(right,label=AXES[0]),"command-label-conflict"),
    ("swapped-stream",replace(left,observations=right.observations),"other-profile"),
    ("sign-reversed",sample(AXES[0],(6,-1,0)),"sign-or-shape"),
    ("unmarked-axis",replace(left,label="unknown"),"command-label-conflict"),
    ("wrong-coordinates",replace(left,frame="image-mirrored"),"wrong-frame"),
    ("wrong-feature-order",replace(left,features=FEATURES[::-1]),"wrong-features"),
    ("mixed-command",replace(left,commands=((0,0,0),(1,1,0),(-1,0,0))),"not-one-axis"),
    ("missing-feature",replace(left,observations=(BASE,(-26,None,-3),(-14,19,-3))),"unknown-observation"),
    ("missing-phase",replace(left,observations=(BASE,left.observations[1])),"unknown-observation"),
    ("wrong-time",replace(left,times=(0,40,20)),"time-key"),
    ("asymmetric",replace(left,observations=(BASE,left.observations[1],(-18,19,-3))),"baseline-residual"),
    ("single-sample-noise",replace(lower,observations=(BASE,(-21,21,-7),lower.observations[2])),"matched"),
    ("isolated-dominant-looks-right",sample(AXES[0],(-6,4,0)),"sign-or-shape"),
]


def assess(r):
    if r.frame!="head-synthetic-v1":
        return "wrong-frame",None,None,None
    if r.features!=FEATURES:
        return "wrong-features",None,None,None
    if r.times!=KEYS:
        return "time-key",None,None,None
    if len(r.commands)!=3 or len(r.observations)!=3 or any(
            len(v)!=3 or any(w is None for w in v) for v in r.observations):
        return "unknown-observation",None,None,None
    active={i for row in r.commands for i,v in enumerate(row) if v!=0}
    if len(active)!=1:
        return "not-one-axis",None,None,None
    idx=next(iter(active))
    if r.commands!=sample(AXES[idx],PROFILES[idx]).commands:
        return "not-one-axis",None,None,None
    if r.label!=AXES[idx]:
        return "command-label-conflict",None,None,None
    z,p,m=r.observations
    g=tuple(Q(a-b,2) for a,b in zip(p,m))
    residual=max(abs(Q(a+b,2)-c) for a,b,c in zip(p,m,z))
    if residual>Q(1,2):
        return "baseline-residual",g,residual,None
    candidates=tuple(AXES[i] for i,w in enumerate(PROFILES) if
                     max(abs(a-b) for a,b in zip(g,w))<=Q(1,2))
    decision=("matched" if candidates==(r.label,) else
              "other-profile" if len(candidates)==1 else "sign-or-shape")
    return decision,g,residual,candidates


def text(v):
    if v is None:
        return "unknown"
    if isinstance(v,tuple):
        return ";".join(map(str,v)) or "none"
    return v


def main():
    arg=ArgumentParser()
    arg.add_argument("--new-dir",type=Path)
    out=arg.parse_args().new_dir
    rows,raw=[],[]
    for name,r,expected in CASES:
        seen,g,h,ids=assess(r)
        if seen!=expected:
            raise RuntimeError((name,expected,seen))
        rows.append((name,r.label,seen,text(g),text(h),text(ids)))
        for i,t in enumerate(r.times):
            q=r.commands[i] if i<len(r.commands) else (None,)*3
            obs=r.observations[i] if i<len(r.observations) else (None,)*3
            raw.append((name,r.label,r.frame,text(r.features),t,*map(text,q),*map(text,obs)))
    header=("case","declared_channel","result","signed_gain_L_R_lower",
            "max_even_residual","matching_profile")
    if out is not None:
        out.mkdir()
        for name,h,data in (
            ("decisions.csv",header,rows),
            ("replays.csv",("case","declared_channel","frame","feature_order","time_ms",
                            *AXES,*FEATURES),raw),
            ("expected_profiles.csv",("channel",*FEATURES),zip(AXES,PROFILES)),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*data])
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*rows])


if __name__=="__main__":
    main()
