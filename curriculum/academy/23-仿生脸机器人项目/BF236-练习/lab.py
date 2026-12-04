from argparse import ArgumentParser
from fractions import Fraction as Q
from pathlib import Path
import csv
import sys

ROLES=("nose-base","nose-upper","fixed-witness","left-corner","right-corner")
BASE=dict(zip(ROLES,((0,0),(0,5),(4,1),(-9,-6),(9,-6))))
ANGLE=(Q(3,5),Q(4,5))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def rot(p,c,s):
    x,y=p
    return c*x-s*y,s*x+c*y


def frame(c=1,s=0,t=(0,0),local=None):
    changes=local or {}
    return {k:None if k in changes and changes[k] is None
            else add(rot(add(p,changes.get(k,(0,0))),c,s),t) for k,p in BASE.items()}


def register(obs, reference="bridge-v1", phase="fixed-pair-v1"):
    if reference!="bridge-v1" or phase!="fixed-pair-v1":
        return "incompatible",None,None,None,None
    a,b,w=(obs[k] for k in ROLES[:3])
    if a is None or b is None:
        return "missing-anchor",None,None,None,None
    if w is None:
        return "missing-witness",None,None,None,None
    dx,dy=sub(b,a)
    if dx*dx+dy*dy!=25:
        return "anchor-length",None,None,None,None
    c,s=Q(dy,5),Q(-dx,5)
    back=lambda p:rot(sub(p,a),c,-s)
    residual=sub(back(w),BASE["fixed-witness"])
    if residual!=(0,0):
        return "witness-conflict",c,s,residual,None
    deltas=tuple(sub(back(obs[k]),BASE[k]) if obs[k] is not None else None for k in ROLES[3:])
    return ("paired" if all(v is not None for v in deltas) else "partial-mouth",
            c,s,residual,deltas)


MOVE=frame(*ANGLE,(12,-5))
BOTH=frame(*ANGLE,(12,-5),{"left-corner":(2,-3),"right-corner":(-1,1)})
LOCAL=frame(local={"left-corner":(2,-3),"right-corner":(-1,1)})
CASES=(
    ("unchanged",frame(),{},("paired",((0,0),(0,0)))),
    ("translation",frame(t=(12,-5)),{},("paired",((0,0),(0,0)))),
    ("rotation",frame(*ANGLE),{},("paired",((0,0),(0,0)))),
    ("rigid-only",MOVE,{},("paired",((0,0),(0,0)))),
    ("local-only",LOCAL,{},("paired",((2,-3),(-1,1)))),
    ("rigid-plus-local",BOTH,{},("paired",((2,-3),(-1,1)))),
    ("left-missing",{**BOTH,"left-corner":None},{},("partial-mouth",(None,(-1,1)))),
    ("nose-missing",{**BOTH,"nose-upper":None},{},("missing-anchor",None)),
    ("witness-missing",{**BOTH,"fixed-witness":None},{},("missing-witness",None)),
    ("scaled", {k:tuple(2*a for a in p) for k,p in MOVE.items()},{},("anchor-length",None)),
    ("mirror",{k:(-p[0],p[1]) for k,p in BOTH.items()},{},("witness-conflict",None)),
    ("nose-wrong-role",{**BOTH,"nose-base":BOTH["nose-upper"],"nose-upper":BOTH["nose-base"]},{},
     ("witness-conflict",None)),
    ("drifting-witness",{**BOTH,"fixed-witness":add(BOTH["fixed-witness"],(1,0))},{},
     ("witness-conflict",None)),
    ("wrong-reference",BOTH,{"reference":"bridge-v2"},("incompatible",None)),
    ("wrong-pair-phase",BOTH,{"phase":"unsynced"},("incompatible",None)),
    ("common-reference-drift",frame(local={k:(1,0) for k in ROLES[:3]}),{},
     ("paired",((-1,0),(-1,0)))),
)


def picture():
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="745" height="262" viewBox="0 0 745 262">',
         '<rect width="745" height="262" fill="white"/>']
    aligned={k:rot(sub(p,BOTH["nose-base"]),ANGLE[0],-ANGLE[1]) for k,p in BOTH.items()}
    for ox,cur,title in ((120,MOVE,"Rigid only, raw"),(368,BOTH,"Rigid + local, raw"),
                         (615,aligned,"After rigid registration")):
        def point(p):return float(ox+6*p[0]), float(121-6*p[1])
        out.append(f'<text x="{ox-98}" y="22">{title}</text>')
        for k,p in BASE.items():
            x,y=point(p); u,v=point(cur[k])
            out.append(f'<line x1="{x:g}" y1="{y:g}" x2="{u:g}" y2="{v:g}" stroke="#aaa"/>')
            out.append(f'<circle cx="{x:g}" cy="{y:g}" r="5" fill="none" stroke="#77838e"/>')
            out.append(f'<circle cx="{u:g}" cy="{v:g}" r="3" fill="{("#1364a1" if "corner" in k else "#b44a18")}"/>')
    return "\n".join(out+['<text x="22" y="245">Open: baseline. Filled: current. Orange: rigid references. Blue: corners.</text>',"</svg>",""])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    dest=p.parse_args().new_dir
    rows,raw=[],[]
    for name,obs,meta,exp in CASES:
        state,c,s,err,d=register(obs,**meta)
        if (state,d)!=exp:
            raise RuntimeError((name,state,d,exp))
        vector=lambda v: None if v is None else ";".join(map(str,v))
        rows.append((name,state,c,s,vector(err),*(map(vector,d) if d is not None else (None,None))))
        for k,q in obs.items():
            raw.append((name,k,*BASE[k],*(q if q is not None else (None,None)),
                        meta.get("reference","bridge-v1"),meta.get("phase","fixed-pair-v1")))
    header=("case","state","cos","sin","registered_witness_error","left_relative_delta","right_relative_delta")
    encode=lambda r:tuple("unknown" if x is None else x for x in r)
    rows=list(map(encode,rows))
    if dest is not None:
        dest.mkdir()
        for name,h,body in (("checks.csv",header,rows),
           ("positions.csv",("case","role","base_x","base_y","obs_x","obs_y","reference","phase"),
            list(map(encode,raw)))):
            with (dest/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*body])
        with (dest/"registration.svg").open("x",encoding="utf-8") as f:
            f.write(picture())
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*rows])


if __name__=="__main__":
    main()
