from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction as F
from pathlib import Path
import csv
import sys

REFS = {"left":(-3,1,0),"right":(3,1,0),"lower":(0,-2,0)}
NORMAL = (0,0,1)
ORIGIN = (0,0,0)
UNITS = "head-fixture-v1"
RIGHT = (1,0,0)
UP = (0,1,0)
FORWARD = (0,0,-1)


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    x,y,z=a; u,v,w=b
    return (y*w-z*v,z*u-x*w,x*v-y*u)


@dataclass(frozen=True)
class Capture:
    center: tuple = (0,0,10)
    right: tuple = RIGHT
    up: tuple = UP
    forward: tuple = FORWARD
    normal: tuple | None = NORMAL
    visible: tuple = ("left","right","lower")
    frame: str = UNITS
    intrinsics: str = "unit-focal-v1"
    phase: str = "rest-v1"


BASE = Capture()
TILTED = replace(BASE, right=(F(3,5),0,F(4,5)), forward=(F(4,5),0,F(-3,5)))


def project(c,p):
    d=sub(p,c.center)
    z=dot(d,c.forward)
    if z<=0:
        return None
    return (F(dot(d,c.right))/z,F(dot(d,c.up))/z)


def valid(c):
    b=(c.right,c.up,c.forward)
    return (all(dot(p,p)==1 for p in b) and
            all(dot(b[i],b[j])==0 for i,j in ((0,1),(1,2),(0,2))) and
            cross(c.right,c.up)==tuple(-v for v in c.forward))


def assess(c):
    if c.frame!=UNITS or c.intrinsics!=BASE.intrinsics or c.phase!=BASE.phase:
        return ("incompatible",None,None,None,None,"unknown")
    if not valid(c):
        return ("invalid-pose",None,None,None,None,"unknown")
    t=sub(c.center,BASE.center)
    t2=dot(t,t)
    heading=dot(c.forward,BASE.forward)
    nview=("unknown" if c.normal is None else
           "invalid" if dot(c.normal,c.normal)!=1 else
           "facing" if dot(c.normal,sub(c.center,ORIGIN))>0 else "not-facing")
    points={name:project(c,p) for name,p in REFS.items() if name in c.visible}
    if len(points)!=len(REFS) or any(p is None for p in points.values()):
        return ("unknown-reference",t2,heading,None,None,nview)
    shifts=[abs(a-b) for name,p in points.items() for a,b in zip(p,project(BASE,REFS[name]))]
    err=max(shifts)
    if nview=="invalid":
        return ("invalid-normal",t2,heading,err,None,nview)
    transition=(t2>1,heading<F(24,25),err>F(1,10))
    kind=("+".join(k for k,v in zip(("translation","aim","image"),transition) if v) or "none")
    return ("recapture-review" if any(transition) else "keep-reference",
            t2,heading,err,kind,nview)


CASES = (
    ("baseline", BASE, "keep-reference"),
    ("small-shift", replace(BASE, center=(F(1,2),0,10)), "keep-reference"),
    ("equality", replace(BASE,center=(1,0,10)), "keep-reference"),
    ("translated", replace(BASE,center=(2,0,10)), "recapture-review"),
    ("tilted", TILTED, "recapture-review"),
    ("roll-only", replace(BASE,right=(0,1,0),up=(-1,0,0)), "recapture-review"),
    ("normal-only", replace(BASE,normal=(F(4,5),0,F(3,5))), "keep-reference"),
    ("normal-unknown", replace(BASE,normal=None), "keep-reference"),
    ("normal-away", replace(BASE,normal=(0,0,-1)), "keep-reference"),
    ("bad-normal", replace(BASE,normal=(0,0,2)), "invalid-normal"),
    ("occluded", replace(TILTED,visible=("right","lower")), "unknown-reference"),
    ("behind-camera", replace(BASE,center=(0,0,-10)), "unknown-reference"),
    ("flipped-axis", replace(BASE,right=(-1,0,0)), "invalid-pose"),
    ("wrong-phase", replace(BASE,phase="moving-v2"), "incompatible"),
    ("wrong-frame", replace(BASE,frame="room-frame"), "incompatible"),
    ("wrong-intrinsics", replace(BASE,intrinsics="changed-focal"), "incompatible"),
)


def picture():
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="300" viewBox="0 0 760 300">',
         '<rect width="760" height="300" fill="white"/>']
    for i,(name,c) in enumerate((("baseline",BASE),("camera tilted",TILTED),
                                 ("surface normal only",CASES[6][1]))):
        ox=124+245*i
        def screen(p): return (float(ox+12*p[0]),float(230-12*p[2]))
        def arrow(a,b,col):
            x,y=screen(a); u,v=screen(b)
            return (f'<line x1="{x:g}" y1="{y:g}" x2="{u:g}" y2="{v:g}" '
                    f'stroke="{col}" stroke-width="3"/><circle cx="{u:g}" cy="{v:g}" r="3" fill="{col}"/>')
        def tip(a,b): return tuple(x+4*v for x,v in zip(a,b))
        svg.append(f'<text x="{ox-85}" y="30">{name}</text>')
        svg.append(arrow((-4,0,0),(4,0,0),"#777"))
        svg.append(arrow(ORIGIN,tip(ORIGIN,c.normal),"#c65316"))
        svg.append(arrow(c.center,tip(c.center,c.forward),"#155ca2"))
        x,y=screen(c.center)
        svg.append(f'<rect x="{x-6:g}" y="{y-6:g}" width="12" height="12" fill="#222"/>')
    return "\n".join(svg+['<text x="27" y="272">x-z section: orange surface normal; blue optical forward; black camera center.</text>',
                           '</svg>',''])


def main():
    parser=ArgumentParser()
    parser.add_argument("--new-dir",type=Path)
    out=parser.parse_args().new_dir
    data,projects=[],[]
    for name,c,expected in CASES:
        r=assess(c)
        if r[0]!=expected:
            raise RuntimeError((name,r))
        data.append((name,*r))
        for role,p in REFS.items():
            xy=project(c,p) if valid(c) and c.phase==BASE.phase and c.frame==UNITS and c.intrinsics==BASE.intrinsics and role in c.visible else None
            projects.append((name,role,*p,*(xy or (None,None))))
    lookup={r[0]:r[1:] for r in data}
    if lookup["translated"][:5]!=("recapture-review",4,1,F(1,5),"translation+image"):
        raise RuntimeError("translation gold")
    if lookup["equality"][:5]!=("keep-reference",1,1,F(1,10),"none"):
        raise RuntimeError("equality gold")
    if lookup["roll-only"][:5]!=("recapture-review",0,1,F(2,5),"image"):
        raise RuntimeError("roll gold")
    if lookup["normal-away"][-1]!="not-facing" or lookup["occluded"][1:4]!=(0,F(3,5),None):
        raise RuntimeError("unknown/facing gold")
    header=("case","state","center_shift_squared","forward_dot_baseline",
            "max_projected_component_shift","triggers","local_normal_facing")
    encode=lambda row: tuple("unknown" if v is None else v for v in row)
    rows=[encode(r) for r in data]
    if out is not None:
        out.mkdir()
        for name,h,records in (
            ("checks.csv",header,rows),
            ("projected.csv",("case","role","x","y","z","u","v"),[encode(r) for r in projects]),
            ("poses.csv",("case","center","right","up","forward","normal","visible","frame","intrinsics","phase"),
             [encode((name,c.center,c.right,c.up,c.forward,c.normal,c.visible,c.frame,c.intrinsics,c.phase))
              for name,c,_ in CASES]),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*records])
        with (out/"section.svg").open("x",encoding="utf-8") as f:
            f.write(picture())
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*rows])


if __name__=="__main__":
    main()
