from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import csv
import sys

ROLES = ("left-corner", "right-corner", "upper-center", "lower-center")
TIMES = (0, 20, 40, 60, 80)
GAIN = (Q(0), Q(1,2), Q(1), Q(1,2), Q(0))
VECTORS = ((-6,0), (3,0), (0,2), (0,-4))


@dataclass(frozen=True)
class Face:
    name: str
    width: int
    height: int
    base: tuple
    axes: str = "left-negative-up-positive"
    units: str = "synthetic-plane"
    roles: tuple = ROLES


A = Face("A", 60, 40, ((-30,0),(30,0),(0,2),(0,-2)))
B = Face("B", 100, 24, ((-50,3),(50,5),(0,3),(0,-5)))


def comparable(face):
    return (face.width > 0 and face.height > 0 and face.units == A.units
            and face.axes == A.axes and face.roles == ROLES
            and len(face.base) == len(ROLES)
            and all(point is not None for point in face.base))


def pose(face, policy, gain):
    if not comparable(face) or policy not in ("same-displacement", "same-ratio"):
        return None
    sx,sy = ((Q(1),Q(1)) if policy=="same-displacement"
             else (Q(face.width,A.width),Q(face.height,A.height)))
    d = tuple((dx*sx*gain,dy*sy*gain) for dx,dy in VECTORS)
    p = tuple((x+dx,y+dy) for (x,y),(dx,dy) in zip(face.base,d))
    return d,p


def metrics(face, displacement, points):
    w = points[1][0]-points[0][0]
    gap = points[2][1]-points[3][1]
    open_delta = displacement[2][1]-displacement[3][1]
    left,right = -displacement[0][0],displacement[1][0]
    return w,gap,left,right,open_delta,left/face.width,right/face.width,open_delta/face.height


def picture():
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="420" viewBox="0 0 720 420">',
           '<rect width="720" height="420" fill="#fff"/>',
           '<text x="210" y="25">Same displacement</text><text x="510" y="25">Same relative ratio</text>']
    for row,face in enumerate((A,B)):
        y=112+row*190
        lines.append(f'<text x="24" y="{y}">Face {face.name}</text>')
        for x,policy in ((275,"same-displacement"),(555,"same-ratio")):
            d,p=pose(face,policy,Q(1))
            lines.append(f'<rect x="{x-face.width}" y="{y-face.height}" width="{2*face.width}" height="{2*face.height}" fill="none" stroke="#999"/>')
            for geom,color in ((face.base,"#858d99"),(p,"#145ca1")):
                coords=" ".join(f"{float(x+2*geom[j][0]):g},{float(y-2*geom[j][1]):g}" for j in (0,2,1,3))
                lines.append(f'<polygon points="{coords}" fill="none" stroke="{color}" stroke-width="2"/>')
            lines.append(f'<text x="{x-92}" y="{y+58}" font-size="13">width {face.width}; height {face.height}</text>')
    return "\n".join(lines+['<text x="24" y="405">Common scale. Grey: rest. Blue: peak. Box: fixed reference.</text>',"</svg>",""])


def main():
    parser=ArgumentParser()
    parser.add_argument("--new-dir",type=Path)
    out=parser.parse_args().new_dir
    motions,summaries,loss=[],[],[]
    for f,rule in product((A,B),("same-displacement","same-ratio")):
        for t,g in zip(TIMES,GAIN):
            d,p=pose(f,rule,g)
            for name,base,pair,xy in zip(ROLES,f.base,d,p):
                motions.append((f.name,rule,t,name,*base,*pair,*xy,pair[0]/f.width,pair[1]/f.height))
            w,gap,left,right,opening,nl,nr,no=metrics(f,d,p)
            if t==40:
                summaries.append((f.name,rule,w,gap,left,right,opening,nl,nr,no))
            loss.append((f.name,rule,t,nl,nr,no,f.width,f.height,
                         f.base[2][1]-f.base[3][1],opening,gap))
    expected=[
        ("A","same-displacement",69,10,6,3,6,Q(1,10),Q(1,20),Q(3,20)),
        ("A","same-ratio",69,10,6,3,6,Q(1,10),Q(1,20),Q(3,20)),
        ("B","same-displacement",109,14,6,3,6,Q(3,50),Q(3,100),Q(1,4)),
        ("B","same-ratio",115,Q(58,5),10,5,Q(18,5),Q(1,10),Q(1,20),Q(3,20)),
    ]
    if summaries!=expected:
        raise RuntimeError(summaries)
    for bad in (replace(B,width=0),replace(B,height=-1),replace(B,axes="mirrored"),
                replace(B,units="unverified-pixels"),replace(B,roles=ROLES[::-1]),
                replace(B,base=(None,*B.base[1:]))):
        if pose(bad,"same-ratio",Q(1)) is not None:
            raise RuntimeError("invalid geometry was normalized")
    if pose(B,"unknown",Q(1)) is not None:
        raise RuntimeError("unrecognized policy was applied")
    ratios=[tuple(r[2:6] for r in loss if r[:2]==(f,"same-ratio")) for f in ("A","B")]
    if ratios[0]!=ratios[1]:
        raise RuntimeError("normalized identity witness is absent")
    for _,_,t,_,bx,by,dx,dy,x,y,_,_ in motions:
        if (x,y)!=(bx+dx,by+dy) or (t in (0,80) and (dx,dy)!=(0,0)):
            raise RuntimeError("raw reconstruction or endpoint failed")
    header=("face","policy","width_peak","gap_peak","left_out","right_out","gap_change",
            "left_out_over_width","right_out_over_width","gap_change_over_height")
    if out is not None:
        out.mkdir()
        for name,head,rows in (
            ("peaks.csv",header,summaries),
            ("points.csv",("face","policy","time_ms","role","rest_x","rest_y","dx","dy",
                           "x","y","dx_over_width","dy_over_height"),motions),
            ("normalization_audit.csv",("face","policy","time_ms","left_ratio","right_ratio",
                                        "gap_ratio","ref_width","ref_height","rest_gap",
                                        "raw_gap_change","raw_gap"),loss),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([head,*rows])
        with (out/"geometry.svg").open("x",encoding="utf-8") as f:
            f.write(picture())
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*summaries])


if __name__=="__main__":
    main()
