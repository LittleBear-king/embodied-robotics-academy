"""Independent standard-library scene/face-contact and evidence audit in mm."""
import argparse
from fractions import Fraction as Q
from html import escape
from itertools import combinations
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def load():
    data=json.loads((HERE/"scene.json").read_text(encoding="utf-8"),parse_float=Q)
    if (data["revision"]!="j040-course-r1" or data["unit"]!="mm" or
        data["frame"]!="course-reference-xyz-mm"):
        raise ValueError("wrong fixture identity")
    parts=data["parts"]
    ids=[p["id"] for p in parts]
    if len(set(ids))!=len(ids):
        raise ValueError("duplicated part")
    for p in parts:
        if len(p["origin"])!=3 or len(p["size"])!=3 or min(p["size"])<=0:
            raise ValueError("outside cubic fixture")
    pairs={frozenset((a,b)) for a,b in data["planned_face_contacts"]}
    if any(len(pair)!=2 or not pair<=set(ids) for pair in pairs):
        raise ValueError("unknown or single-member face entry")
    return parts,pairs


def extent(p,exploded=False):
    x,y,z=map(Q,p["origin"])
    if exploded:
        z+=p["view_offset_z"]
    return tuple((a,a+Q(b)) for a,b in zip((x,y,z),p["size"]))


def intersection(a,b):
    lengths=[min(hi,hj)-max(lo,lj) for (lo,hi),(lj,hj) in zip(a,b)]
    if min(lengths)<0:
        return "separate",Q(0)
    if not min(lengths):
        return ("face" if lengths.count(0)==1 else "edge_or_point"),Q(0)
    x,y,z=lengths
    return "volume",x*y*z


def report(parts,allowed,exploded=False):
    result=[]
    for a,b in combinations(parts,2):
        pair=frozenset((a["id"],b["id"]))
        state,v=intersection(extent(a,exploded),extent(b,exploded))
        result.append((a["id"],b["id"],state,v,pair in allowed))
    return result


def side_svg(parts,path):
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="430" viewBox="0 0 980 430">',
           '<rect width="980" height="430" fill="#fff"/>',
           '<text x="34" y="24" font-size="18" font-family="sans-serif">Synthetic assembly audit | x-z projection (mm)</text>',
           '<text x="34" y="43" font-size="12" font-family="sans-serif">Projected overlap is not a collision test; exploded offsets are not a motion path.</text>']
    for x0,exploded in ((50,False),(530,True)):
        lines.append(f'<text x="{x0}" y="67" font-size="15" font-family="sans-serif">' +
                     ("Exploded illustration" if exploded else "As-assembled suspect pose")+'</text>')
        lines.append(f'<path d="M{x0-12} 325H{x0+360}" stroke="#334155"/>')
        for p,color in zip(parts,("#475569","#2563eb","#f59e0b","#16a34a")):
            (xl,xh),_,(zl,zh)=extent(p,exploded)
            x=x0+float(xl)*10
            y=325-float(zh)*6
            w=float(xh-xl)*10
            h=float(zh-zl)*6
            lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" fill-opacity=".42" stroke="{color}"/>')
        for i,(p,color) in enumerate(zip(parts,("#475569","#2563eb","#f59e0b","#16a34a"))):
            label=escape(p["id"] + (f' z offset +{p["view_offset_z"]}' if exploded else ""))
            lines.append(f'<text x="{x0}" y="{350+16*i}" font-size="12" fill="{color}" font-family="sans-serif">{label}</text>')
    lines.append("</svg>")
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--svg",type=Path)
    args=p.parse_args()
    parts,allowed=load()
    for state in (False,True):
        print("illustration only" if state else "assembled pose",report(parts,allowed,state))
    print("NOT RELEASED: synthetic overlap, no mechanism sweep or physical validation")
    if args.svg:
        side_svg(parts,args.svg)
