"""Offline synthetic encoder alignment and planar cable reach evidence."""
from dataclasses import dataclass, replace
from html import escape
from math import hypot
from pathlib import Path
import argparse


@dataclass(frozen=True)
class Geometry:
    center_gap_mm: float = 1.20
    face_radius_mm: float = 2.0
    tilt_x: float = .025
    tilt_y: float = .020
    combined_axial_bound_mm: float = .08
    x_offset_mm: float = .06
    y_offset_mm: float = -.03
    x_bound_mm: float = .08
    y_bound_mm: float = .07


BASE=Geometry()
STRAIGHT=((2,0),(10,0))
PAPER_DETOUR=((2,0),(4,3),(8,3),(10,0))
WITNESS=(6,0)
KEEP_OUT_PLUS_ENVELOPE=1.2


def bounds(g):
    if min(g.center_gap_mm,g.face_radius_mm)<=0 or min(g.combined_axial_bound_mm,g.x_bound_mm,g.y_bound_mm)<0:
        raise ValueError("unsupported reference geometry")
    spread=g.face_radius_mm*hypot(g.tilt_x,g.tilt_y)+g.combined_axial_bound_mm
    lower,upper=g.center_gap_mm-spread,g.center_gap_mm+spread
    radial=hypot(abs(g.x_offset_mm)+g.x_bound_mm,abs(g.y_offset_mm)+g.y_bound_mm)
    return {"axial_interval_mm":(lower,upper),"radial_upper_mm":radial,
            "axial_demo_only":"within_fixture_window" if .9<=lower<=upper<=1.4 else "does_not_certify_fixture_window",
            "radial_demo_only":"within_fixture_window" if radial<=.25 else "does_not_certify_fixture_window"}


def nearest(a,b,point):
    x,y=a
    vx,vy=b[0]-x,b[1]-y
    wx,wy=point[0]-x,point[1]-y
    vv=vx*vx+vy*vy
    if vv==0:
        raise ValueError("zero length candidate edge")
    t=max(0,min(1,(wx*vx+wy*vy)/vv))
    return hypot(wx-t*vx,wy-t*vy)


def route(segment_points,keep_out_center=WITNESS,inflated_radius=KEEP_OUT_PLUS_ENVELOPE,max_length=12):
    if inflated_radius<=0 or len(segment_points)<2 or max_length<=0:
        raise ValueError("requires represented positive limits and a path")
    if segment_points[0]!=STRAIGHT[0] or segment_points[-1]!=STRAIGHT[-1]:
        raise ValueError("candidate does not preserve paper attachment endpoints")
    segments=list(zip(segment_points,segment_points[1:]))
    clearance=min(nearest(a,b,keep_out_center) for a,b in segments)-inflated_radius
    length=sum(hypot(b[0]-a[0],b[1]-a[1]) for a,b in segments)
    return clearance,length,clearance>0 and length<=max_length


def svg(path):
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="410" viewBox="0 0 960 410">',
           '<rect width="960" height="410" fill="white"/>',
           '<text x="30" y="27" font-size="19" font-family="sans-serif">Synthetic magnet alignment and cable-layout witness</text>',
           '<text x="30" y="48" font-size="12" font-family="sans-serif">Separate side and plan views; not a fabrication or wiring drawing.</text>',
           '<text x="45" y="98" font-size="15">Side view (gap exaggerated)</text>',
           '<rect x="95" y="128" width="225" height="42" fill="#9955cc" opacity=".6"/>',
           '<text x="115" y="155">magnet face proxy</text>',
           '<path d="M207 111V265" stroke="#475569" stroke-dasharray="4,4"/>',
           '<path d="M330 170V210" stroke="#1d4ed8" stroke-width="2"/>',
           '<text x="340" y="195">gap</text>',
           '<rect x="165" y="210" width="88" height="28" fill="#44aa88"/>',
           '<text x="179" y="229">sensor</text>',
           '<rect x="115" y="238" width="190" height="31" fill="#dddddd"/>',
           '<text x="160" y="259">bracket proxy</text>',
           '<text x="465" y="98" font-size="15">Plan view (paper route, mm)</text>']
    def xy(p): return (490+36*p[0],310-36*p[1])
    x,y=xy(WITNESS)
    lines.append(f'<circle cx="{x}" cy="{y}" r="{36*KEEP_OUT_PLUS_ENVELOPE}" fill="#fca5a5" fill-opacity=".6" stroke="#991b1b"/>')
    for data,color,label in ((STRAIGHT,"#991b1b","Straight blocked"),(PAPER_DETOUR,"#1d4ed8","Polyline clears represented disk only")):
        pp=" ".join(f"{x},{y}" for x,y in map(xy,data))
        lines.append(f'<polyline points="{pp}" fill="none" stroke="{color}" stroke-width="3"/>')
        lines.append(f'<text x="490" y="{369 if data==STRAIGHT else 394}" fill="{color}">{escape(label)}</text>')
    lines.append("</svg>")
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--svg",type=Path)
    args=p.parse_args()
    print("SYNTHETIC ONLY",bounds(BASE))
    print("shifted geometry",bounds(replace(BASE,center_gap_mm=1.37,x_offset_mm=.25)))
    print("straight",route(STRAIGHT),"represented alternate",route(PAPER_DETOUR))
    if args.svg:
        svg(args.svg)
