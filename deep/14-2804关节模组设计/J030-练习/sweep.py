"""Exact synthetic rotating-phase and signed clearance gate; no real gear ratings."""
from dataclasses import dataclass
from fractions import Fraction as Q
from html import escape
from pathlib import Path
import argparse

NS, NR, NP, PLANETS = 25, 77, 26, 3


def phases(t, planets=PLANETS):
    if planets < 1 or (NS+NR) % planets:
        raise ValueError("equal-spacing phase condition failed")
    t = Q(t)
    return tuple((NR*t+Q(NR*i,planets))%1 for i in range(planets))


def circular_distance(x,y):
    d = (Q(x)-Q(y))%1
    return min(d,1-d)


@dataclass(frozen=True)
class Trace:
    name: str
    base_um: Q
    depth_um: Q
    center_turn: Q
    radius_turn: Q

    def __post_init__(self):
        if self.depth_um < 0 or not 0 < self.radius_turn <= Q(1,2):
            raise ValueError("invalid triangular notch")
    def g(self,t):
        notch = max(Q(0), 1-circular_distance(t,self.center_turn)/self.radius_turn)
        return self.base_um-self.depth_um*notch
    def speed_bound(self):
        return self.depth_um/self.radius_turn


TRACES = (
    Trace("planet A: clean toy lane",Q(12),Q(2),Q(".24"),Q(".10")),
    Trace("planet B: local clash",Q(12),Q(16),Q(".173"),Q(".007")),
    Trace("planet C: seam review",Q(12),Q(10),Q(".997"),Q(".005")),
)


def classify(trace,samples,margin=Q(1)):
    margin = Q(margin)
    if samples < 4 or margin < 0:
        raise ValueError("at least four grid samples and a nonnegative margin")
    points=[(Q(i,samples),trace.g(Q(i,samples))) for i in range(samples)]
    witness=min(points,key=lambda row:row[1])
    lower=witness[1]-trace.speed_bound()/Q(2*samples)
    state=("negative_witness" if witness[1] < 0 else "bounded_above_margin"
           if lower>margin else "insufficient_resolution")
    return {"status":state,"sampled_min":witness[1],"at_turn":witness[0],
            "continuous_lower":lower}


def svg(output):
    def xy(t,g):
        return 90+780*float(t), 250-11*float(g)
    content=['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="330" viewBox="0 0 920 330">',
             '<rect width="920" height="330" fill="white"/>',
             '<text x="90" y="26" font-family="sans-serif" font-size="17">Synthetic whole-turn signed clearance (not measured)</text>',
             '<text x="90" y="45" font-family="sans-serif" font-size="12">x: carrier turn, y: clearance in micrometres; dots: 20 samples on B</text>']
    for g in (-5,0,5,10,15):
        _,y=xy(0,g)
        content.append(f'<path d="M90 {y}H870" stroke="{ "#b91c1c" if g==0 else "#cbd5e1"}"/>')
        content.append(f'<text x="55" y="{y+5}" font-family="sans-serif" font-size="12">{g}</text>')
    for t in (0,.25,.5,.75,1):
        x,y=xy(t,0)
        content.append(f'<text x="{x-8}" y="318" font-family="sans-serif" font-size="12">{t:g}</text>')
    for i,(trace,color) in enumerate(zip(TRACES,("#166534","#2563eb","#9333ea"))):
        knots={Q(0),Q(1)} | {(trace.center_turn+d)%1 for d in (-trace.radius_turn,Q(0),trace.radius_turn)}
        d=" ".join(f'{x:.3f},{y:.3f}' for x,y in (xy(t,trace.g(t)) for t in sorted(knots)))
        content.append(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        content.append(f'<text x="{90+i*230}" y="68" fill="{color}" font-family="sans-serif" font-size="12">{escape(trace.name)}</text>')
    for i in range(20):
        t=Q(i,20)
        x,y=xy(t,TRACES[1].g(t))
        content.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#2563eb"/>')
    content.append("</svg>")
    Path(output).write_text("\n".join(content)+"\n",encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--svg")
    args=p.parse_args()
    print("synthetic only; phase 0",phases(0),"phase 1",phases(1))
    for samples in (20,500,4000):
        for tr in TRACES:
            print(samples,tr.name,classify(tr,samples))
    print("lifespan: UNMEASURED, independent of the fixture geometry status")
    if args.svg:
        svg(args.svg)


if __name__ == "__main__":
    main()
