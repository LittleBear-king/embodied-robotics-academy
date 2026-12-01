"""Ideal synthetic Euler modes; does not rate a physical part."""
import argparse
import math as m
from pathlib import Path
import unittest

NAMES = ("fixed-free", "pinned-pinned", "fixed-pinned", "fixed-fixed")
E, B, H, L, P = 70e9, .008, .004, .300, 500
I = B * H**3 / 12


def fp_root():
    lo, hi = m.pi, 1.5 * m.pi
    for _ in range(56):
        mid = (lo + hi) / 2
        if m.sin(mid) - mid*m.cos(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


BETAS = (m.pi/2, m.pi, fp_root(), 2*m.pi)


def mode(i, t):
    a = BETAS[i]
    z = a*t
    s, c = m.sin(z), m.cos(z)
    if i == 1:
        return s, a*c, -a*a*s, -a**3*c
    if i == 2:
        return (s-z+a*(1-c), a*(c-1+a*s),
                a*a*(-s+a*c), a**3*(-c-a*s))
    return 1-c, a*s, a*a*c, -a**3*s


def critical(i, e=E, inertia=I, length=L):
    if not all(m.isfinite(x) and x > 0 for x in (e, inertia, length)):
        raise ValueError("positive finite inputs required")
    return BETAS[i]**2 * e * inertia / length**2


def quotient(i, n=400, function=mode):
    slopes = curvatures = 0.
    for j in range(n):
        _, d1, d2, _ = function(i, (j+.5)/n)
        slopes += d1*d1
        curvatures += d2*d2
    return curvatures/slopes


def svg(path):
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="780" height="420">',
         '<rect width="780" height="420" fill="white"/>',
         '<g font-family="sans-serif" fill="#223246" stroke="none">',
         '<text x="24" y="30" font-size="19">Ideal Euler first modes | scaled independently</text>',
         '<text x="24" y="398" font-size="13">Horizontal: x/L; vertical: display only, not displacement under 500 N</text>']
    for i, name in enumerate(NAMES):
        values=[mode(i, j/100)[0] for j in range(101)]
        norm=max(map(abs, values))
        y=77+i*82
        pts=" ".join(f"{185+5.5*j:.2f},{y-28*v/norm:.2f}" for j,v in enumerate(values))
        out += [f'<text x="24" y="{y+4}" font-size="13">{name}</text>',
                f'<line x1="185" y1="{y}" x2="735" y2="{y}" stroke="#afbac5"/>',
                f'<polyline points="{pts}" stroke="#155eb3" fill="none" stroke-width="2"/>']
    Path(path).write_text("\n".join(out+["</g></svg>",""]),encoding="utf-8")


class Tests(unittest.TestCase):
    def test_root(self):
        b=BETAS[2]
        self.assertAlmostEqual(b,4.4934094579,places=9)
        self.assertAlmostEqual(m.sin(b)-b*m.cos(b),0,places=12)

    def test_essential_boundaries(self):
        for i in range(4):
            self.assertAlmostEqual(mode(i,0)[0],0)
            if i != 1:
                self.assertAlmostEqual(mode(i,0)[1],0)
            if i != 0:
                self.assertAlmostEqual(mode(i,1)[0],0)
            if i == 3:
                self.assertAlmostEqual(mode(i,1)[1],0)

    def test_natural_boundaries(self):
        for i,t in ((0,1),(1,0),(1,1),(2,1)):
            self.assertAlmostEqual(mode(i,t)[2],0,places=10)
        _,d1,_,d3=mode(0,1)
        self.assertAlmostEqual(d3+BETAS[0]**2*d1,0,places=10)
        self.assertGreater(abs(d3),1)

    def test_independent_integral(self):
        for i,b in enumerate(BETAS):
            self.assertLess(abs(quotient(i, n=1600)-b*b), 2e-6)
        self.assertGreater(quotient(1, function=lambda i,t: (t*(1-t),1-2*t,-2,0)),
                           BETAS[1]**2)

    def test_same_load_and_scale(self):
        vals=[critical(i) for i in range(4)]
        self.assertEqual([v > P for v in vals], [False,False,True,True])
        for i,ratio in enumerate((.25,1,2.0457485159,4)):
            self.assertAlmostEqual(vals[i]/vals[1],ratio,places=8)
            self.assertAlmostEqual(critical(i,length=2*L),vals[i]/4)

    def test_reject_invalid_input(self):
        for val in (0,-1,m.inf,m.nan):
            with self.assertRaises(ValueError):
                critical(0,e=val)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--svg", type=Path)
    args=parser.parse_args()
    if args.test:
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
        if not result.wasSuccessful():
            raise SystemExit(1)
    for i,name in enumerate(NAMES):
        p=critical(i)
        print(f"{name:14} K={m.pi/BETAS[i]:.6f} Pcr={p:8.3f} N P/Pcr={P/p:.5f}")
    if args.svg:
        svg(args.svg)
