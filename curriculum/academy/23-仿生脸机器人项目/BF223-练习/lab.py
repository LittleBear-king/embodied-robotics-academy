"""Synthetic input/displacement loops; not a silicone material model or real data."""
import argparse
import csv
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path

U = (0, 1, 2, 3, 4, 3, 2, 1, 0)


@dataclass(frozen=True)
class Cycle:
    name: str
    times: tuple
    inputs: tuple
    observed: tuple
    independent_zero: tuple
    hold: tuple = ()


BASE = Cycle("base", tuple(range(0,81,10)), U, (0,1,3,5,7,6,5,3,2), (0,0),
             ((100,0,1),(140,0,0)))
FAST = Cycle("fast", tuple(range(0,41,5)), U, (0,0,2,4,6,6,5,4,3), (0,0))
DRIFT = replace(BASE, name="drift", independent_zero=(0,2), hold=(),
                observed=tuple(Q(y) + Q(i,4) for i,y in enumerate(BASE.observed)))
MISSING = replace(BASE, name="missing", observed=(0,1,None,5,7,6,5,3,2))


def analyze(c):
    n = len(c.inputs)
    if n < 5 or n != len(c.observed) or n != len(c.times) or len(c.independent_zero) != 2:
        raise ValueError("invalid cycle shape")
    i = max(range(n), key=c.inputs.__getitem__)
    up, down = c.inputs[:i+1], c.inputs[i:][::-1]
    if up[0] != 0 or up != down or any(a>=b for a,b in zip(up,up[1:])):
        raise ValueError("not a matched increasing/decreasing input grid")
    if any(a>=b for a,b in zip(c.times,c.times[1:])):
        raise ValueError("non-monotonic time")
    hold_times = (c.times[-1],) + tuple(t for t,_,_ in c.hold)
    if any(u != 0 for _,u,_ in c.hold) or any(a >= b for a,b in zip(hold_times,hold_times[1:])):
        raise ValueError("invalid return hold")
    dt = tuple(b-a for a,b in zip(c.times,c.times[1:]))
    speed_abs = tuple(Q(abs(b-a),t) for a,b,t in zip(c.inputs,c.inputs[1:],dt))
    equal_speed = speed_abs[:i] == speed_abs[i:][::-1]
    forward, backward = c.observed[:i+1], c.observed[i:][::-1]
    gaps = tuple(None if y is None or z is None else z-y for y,z in zip(forward,backward))
    area = None if any(y is None for y in gaps) else sum(
        (b-a)*Q(y+z,2) for a,b,y,z in zip(up,up[1:],gaps,gaps[1:]))
    raw_return = gaps[0]
    zero_ok = all(z is not None for z in c.independent_zero) and (
        c.independent_zero[0] == c.independent_zero[1])
    matched_residual = raw_return if zero_ok else None
    return up, gaps, area, raw_return, matched_residual, equal_speed, speed_abs


def matched_residual_delta(a, b):
    ax, _, _, _, r1, match1, speed1 = analyze(a)
    bx, _, _, _, r2, match2, speed2 = analyze(b)
    if ax != bx or speed1 != speed2 or not (match1 and match2):
        raise ValueError("different absolute rates")
    if r1 is None or r2 is None or a.independent_zero != b.independent_zero:
        raise ValueError("unknown endpoint reference/observation")
    return r2-r1  # numerical repeat contrast only, not a material diagnosis


def audit():
    assert analyze(BASE)[1:6] == ((2,2,2,1,0),6,2,2,True)
    assert analyze(FAST)[1:6] == ((3,4,3,2,0),Q(21,2),3,3,True)
    assert analyze(DRIFT)[3:5] == (4,None)
    assert analyze(replace(BASE, independent_zero=(0,None)))[3:5] == (2,None)
    assert analyze(MISSING)[1][2] is None and analyze(MISSING)[2] is None
    assert analyze(replace(BASE, observed=(None,)+BASE.observed[1:]))[3:5] == (None,None)
    assert matched_residual_delta(BASE,BASE) == 0
    skew = replace(BASE, times=(0,10,20,30,40,55,70,85,100), hold=())
    assert analyze(skew)[5] is False
    for bad in (
        lambda: matched_residual_delta(BASE,FAST),
        lambda: matched_residual_delta(BASE,DRIFT),
        lambda: matched_residual_delta(BASE,replace(BASE, independent_zero=(2,2))),
        lambda: matched_residual_delta(BASE,skew),
        lambda: analyze(replace(BASE,inputs=U[:-1]+(1,))),
        lambda: analyze(replace(BASE,hold=((100,1,1),))),
        lambda: analyze(replace(BASE,hold=((79,0,1),))),
    ):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("confounded comparison accepted")


def plot(path):
    def points(xs, ys, x0, y0, sx, sy):
        return " ".join(f"{x0+sx*x},{y0-sy*y}" for x,y in zip(xs,ys))

    l_up = points(U[:5],BASE.observed[:5],75,270,58,28)
    l_down = points(U[4:],BASE.observed[4:],75,270,58,28)
    l_hold = points((80,100,140),(2,1,0),-20,270,4,28)
    path.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 335">
<rect width="640" height="335" fill="#f4f8fb"/>
<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
<path d="M0,0 L7,3 L0,6 Z" fill="#2f4057"/></marker></defs>
<g font-family="sans-serif" font-size="14" fill="#11273e">
<text x="45" y="28">SYNTHETIC ONLY — command vs. observed displacement</text>
<text x="70" y="300">Command u (0 to 4)</text>
<text x="345" y="300">Hold time (80 / 100 / 140 ms)</text>
<text x="325" y="75">Return, residual = 2</text><text x="325" y="95">Hold at command zero</text>
<text x="5" y="58">y = 7</text><text x="5" y="266">y = 0</text>
<text x="86" y="105" fill="#00777d">decreasing u</text>
<text x="166" y="250" fill="#a73f48">increasing u</text>
</g>
<path d="M75,50 V270 H308 M300,155 V270 H560" fill="none" stroke="#8896a9" />
<g stroke-width="3" fill="none" marker-mid="url(#a)" marker-end="url(#a)">
<polyline points="{l_up}" stroke="#a73f48"/><polyline points="{l_down}" stroke="#00777d"/>
<polyline points="{l_hold}" stroke="#4661a2"/>
</g>
<circle cx="75" cy="214" r="5" fill="#00777d"/><circle cx="75" cy="270" r="5" fill="#a73f48"/>
</svg>
""",encoding="utf-8")


def export(root):
    root.mkdir()
    plot(root/"loop.svg")
    with (root/"cycles.csv").open("x",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(("case","t_ms","stage","command","toy_displacement","zero_before","zero_after"))
        for c in (BASE,FAST,DRIFT,MISSING):
            for i,(t,u,y) in enumerate(zip(c.times,c.inputs,c.observed)):
                w.writerow((c.name,t,"up" if i<4 else "turn" if i==4 else "down",u,y,*c.independent_zero))
            for t,u,y in c.hold:
                w.writerow((c.name,t,"hold",u,y,*c.independent_zero))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    args=p.parse_args()
    audit()
    print("SYNTHETIC ONLY - no physical measurements or material parameters")
    for c in (BASE,FAST,DRIFT,MISSING):
        _, gaps, area, raw, residual, matched, _ = analyze(c)
        print(c.name,"gaps=",tuple("unknown" if x is None else str(x) for x in gaps),
              "signed_gap_integral=",str(area),"raw_return=",str(raw),"usable_residual=",str(residual),
              "matched_abs_branch_rates=",matched)
    if args.new_dir:
        export(args.new_dir)
    print("checks passed")
