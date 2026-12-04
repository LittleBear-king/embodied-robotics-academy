from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path
import csv
import sys

ROLES=("rigid-ref","left-corner","right-corner","upper-mid","lower-mid")
TIMES=(0,20,40,60,80)
GAIN=(Q(0),Q(1,2),Q(1),Q(1,2),Q(0))
FRAME="head-ortho-v1"
UNIT="synthetic-length"
BASE=((-3,-3,0),(-12,0,1),(12,0,1),(0,2,2),(0,-2,2))
DELTA={
    "A":((0,0,0),(3,0,1),(-3,0,1),(0,-1,2),(0,1,2)),
    "B":((0,0,0),(3,0,1),(-3,0,1),(0,-1,6),(0,1,6)),
}


@dataclass(frozen=True)
class View:
    scene: str
    time: int
    axis: str
    points: dict
    frame: str = FRAME
    unit: str = UNIT


def truth(scene,g):
    return {k:tuple(x+g*v for x,v in zip(p,d)) for k,p,d in zip(ROLES,BASE,DELTA[scene])}


def view(scene,t,g,axis):
    dim=0 if axis=="front" else 2
    return View(scene,t,axis,{k:(p[dim],p[1]) for k,p in truth(scene,g).items()})


def point(v,k):
    return v.points.get(k) if v is not None else None


def fuse(front,side):
    if front is None or side is None:
        return "view-missing",{}
    if front.axis!="front" or side.axis!="side":
        return "wrong-axis",{}
    if (front.scene,front.time)!=(side.scene,side.time):
        return "pair-key",{}
    if front.frame!=FRAME or side.frame!=FRAME or front.unit!=UNIT or side.unit!=UNIT:
        return "frame-or-unit",{}
    out={}
    for k in ROLES:
        a,b=point(front,k),point(side,k)
        if a is not None and b is not None:
            out[k]=None if a[1]!=b[1] else (a[0],a[1],b[0])
        else:
            out[k]=None
    if any(point(front,k) is not None and point(side,k) is not None and
           point(front,k)[1]!=point(side,k)[1] for k in ROLES):
        return "shared-axis-conflict",out
    return ("paired" if all(v is not None for v in out.values()) else "partial-pair"),out


def measures(front,side):
    state,xyz=fuse(front,side)
    width=depth=None
    if front is not None and (front.axis,front.frame,front.unit)==("front",FRAME,UNIT):
        left,right=(point(front,k) for k in ("left-corner","right-corner"))
        if left is not None and right is not None and right[0]>left[0]:
            width=right[0]-left[0]
    if side is not None and (side.axis,side.frame,side.unit)==("side",FRAME,UNIT):
        ref,lip=(point(side,k) for k in ("rigid-ref","upper-mid"))
        if ref is not None and lip is not None:
            depth=lip[0]-ref[0]
    if state in ("wrong-axis","pair-key","frame-or-unit","shared-axis-conflict"):
        return state,width,None,None
    return state,width,depth,xyz.get("upper-mid")


def pic():
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="338" viewBox="0 0 720 338">',
         '<rect width="720" height="338" fill="white"/>',
         '<text x="235" y="23">Front: x, y</text><text x="492" y="23">Side: z, y</text>']
    for i,scene in enumerate(("A","B")):
        cy=99+145*i
        out.append(f'<text x="25" y="{cy}">Toy {scene}</text>')
        for cx,axis in ((280,"front"),(520,"side")):
            for t,g,color in ((0,Q(0),"#888"),(40,Q(1),"#16598c")):
                v=view(scene,t,g,axis)
                for k,(u,w) in v.points.items():
                    if k.startswith("rigid"): color2="#ae531b"
                    else: color2=color
                    out.append(f'<circle aria-label="{k}" cx="{float(cx+8*u):g}" cy="{float(cy-8*w):g}" r="4" fill="{color2}"/>')
    return "\n".join(out+['<text x="22" y="318">Orange: rigid reference. Grey: rest. Blue: peak. Synthetic points only.</text>',"</svg>",""])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    out=p.parse_args().new_dir
    poses,rows,checks=[],[],[]
    for s in ("A","B"):
        for t,g in zip(TIMES,GAIN):
            f,h=view(s,t,g,"front"),view(s,t,g,"side")
            for v in (f,h):
                for k,(u,w) in v.points.items():
                    poses.append((s,t,v.axis,k,u,w))
            state,w,z,xyz=measures(f,h)
            if fuse(f,h)[1]!=truth(s,g):
                raise RuntimeError("reconstruction differs")
            rows.append((s,t,state,w,z,xyz))
    a,b=(view("A",40,Q(1),axis) for axis in ("front","side"))
    c,d=(view("B",40,Q(1),axis) for axis in ("front","side"))
    if a.points!=c.points or measures(a,b)[1:3]!=(18,4) or measures(c,d)[1:3]!=(18,8):
        raise RuntimeError("front ambiguity witness failed")
    def edit(v,k,x):
        return replace(v,points={**v.points,k:x})
    variants=(
      ("front-only",c,None,("view-missing",18,None,None)),
      ("side-only",None,d,("view-missing",None,8,None)),
      ("side-upper-occluded",c,edit(d,"upper-mid",None),("partial-pair",18,None,None)),
      ("side-lower-occluded",c,edit(d,"lower-mid",None),("partial-pair",18,8,(0,1,8))),
      ("front-corner-occluded",edit(c,"left-corner",None),d,("partial-pair",None,8,(0,1,8))),
      ("reference-occluded",c,edit(d,"rigid-ref",None),("partial-pair",18,None,(0,1,8))),
      ("wrong-time",c,view("B",60,Q(1,2),"side"),("pair-key",18,None,None)),
      ("wrong-scene",c,b,("pair-key",18,None,None)),
      ("shared-axis-conflict",c,edit(d,"upper-mid",(8,2)),("shared-axis-conflict",18,None,None)),
      ("wrong-unit",c,replace(d,unit="uncalibrated-pixels"),("frame-or-unit",18,None,None)),
      ("wrong-frame",c,replace(d,frame="room"),("frame-or-unit",18,None,None)),
      ("wrong-axis",c,replace(d,axis="front"),("wrong-axis",18,None,None)),
    )
    for name,f,h,expected in variants:
        actual=measures(f,h)
        if actual!=expected:
            raise RuntimeError((name,actual,expected))
        checks.append((name,*actual))
    header=("case","state","front_width","upper_relative_protrusion","upper_xyz")
    def encode(rows):
        return [tuple("unknown" if w is None else tuple(str(a) for a in w)
                      if isinstance(w,tuple) else w for w in r) for r in rows]
    if out is not None:
        out.mkdir()
        for name,h,data in (
            ("checks.csv",header,checks),
            ("results.csv",("scene","time_ms","state","front_width","upper_relative_protrusion","upper_xyz"),rows),
            ("projections.csv",("scene","time_ms","view","role","horizontal","vertical"),poses),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*encode(data)])
        with (out/"orthographic.svg").open("x",encoding="utf-8") as f:
            f.write(pic())
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*encode(checks)])


if __name__=="__main__":
    main()
