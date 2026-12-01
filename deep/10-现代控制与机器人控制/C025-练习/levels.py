"""Draw and audit two analytic sublevels for a synthetic damped pendulum."""
import argparse
import math
import unittest
from pathlib import Path

ANGLE, SPEED = .7, .65
LEVELS = (.1, .2)
B = .6


def potential(q):
    return 2*math.sin(q/2)**2


def energy(q, w):
    return potential(q) + w*w/2


def bound(c):
    if not 0 <= c < 2:
        raise ValueError("single-well level requires 0 <= c < 2")
    return 2*math.asin(math.sqrt(c/2)), math.sqrt(2*c)


def field(q, w):
    return w, -math.sin(q)-B*w


def step(q, w, h):
    a,b = field(q,w)
    c,d = field(q+h*a/2,w+h*b/2)
    e,f = field(q+h*c/2,w+h*d/2)
    g,i = field(q+h*e,w+h*f)
    return q+h*(a+2*c+2*e+g)/6, w+h*(b+2*d+2*f+i)/6


def run(q, w, h=.01, n=4000):
    maxq, maxw, maxv = abs(q), abs(w), energy(q,w)
    for _ in range(n):
        q,w = step(q,w,h)
        maxq, maxw, maxv = max(maxq,abs(q)), max(maxw,abs(w)), max(maxv,energy(q,w))
    return q,w,maxq,maxw,maxv


def lower_angle_at(q0, w0, t):
    """Comparison on short interval where lower bound on w remains positive."""
    if w0 <= 0 or t < 0 or w0-(1+B*w0)*t <= 0:
        raise ValueError("admissible short interval has positive comparison speed")
    return q0 + w0*t - (1+B*w0)*t*t/2


def render(path):
    def xy(q,w):
        return 350+325*q, 260-300*w

    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 520" role="img">',
         '<title>Certified analytic sublevels versus an instantaneous safety box</title>',
         '<rect width="700" height="520" fill="white"/>']
    x,y=xy(-ANGLE,SPEED)
    out += [f'<rect x="{x}" y="{y}" width="{650*ANGLE}" height="{600*SPEED}" fill="#eef4fa" stroke="#455a64"/>',
            '<path d="M30 260H670 M350 35V485" fill="none" stroke="#a0a0a0"/>']
    for c,color in reversed(tuple(zip(LEVELS,("#007c85","#8c39a5")))):
        aq,_=bound(c)
        upper=[(-aq+2*aq*j/180, 1) for j in range(181)]
        points=upper+[(q,-sign) for q,sign in reversed(upper)]
        coords=" ".join(f"{x:.3f},{y:.3f}" for q,sign in points
                        for x,y in [xy(q,sign*math.sqrt(max(0.,2*(c-potential(q)))))])
        out.append(f'<polygon points="{coords}" fill="none" stroke="{color}" stroke-width="3"/>')
    for q,w,label in ((.625,.16,"A"),(.68,.50,"B"),(.9,0.,"C")):
        x,y=xy(q,w)
        out += [f'<circle cx="{x}" cy="{y}" r="5" fill="#d0471d"/>',
                f'<text x="{x+7}" y="{y-7}">{label}</text>']
    out += ['<text x="18" y="25" font-size="17">q vs w: V=0.10 (teal), V=0.20 (purple), safety box (gray)</text>',
            '<text x="674" y="264">q</text><text x="354" y="48">w</text></svg>']
    with path.open("x",encoding="utf-8") as f:
        f.write("\n".join(out)+"\n")


class Evidence(unittest.TestCase):
    def test_levels_and_box(self):
        c1,c2=LEVELS
        aq1,aw1=bound(c1)
        aq2,aw2=bound(c2)
        self.assertLess(0,aq1)
        self.assertLess(aq1,aq2)
        self.assertLess(aq2,ANGLE)
        self.assertLess(aw1,aw2)
        self.assertLess(aw2,SPEED)
        self.assertAlmostEqual(potential(aq2),c2,places=14)
        self.assertAlmostEqual(aw2**2/2,c2,places=14)

    def test_exact_contours_sampled_as_regression(self):
        for c in LEVELS:
            aq,_=bound(c)
            for j in range(-30,31,3):
                q=aq*j/30
                w=math.sqrt(max(0.,2*(c-potential(q))))*(-1)**(j//3)
                self.assertAlmostEqual(energy(q,w),c,places=14)
                _,_,mq,mw,mv=run(q,w,n=800)
                self.assertLessEqual(mq,ANGLE)
                self.assertLessEqual(mw,SPEED)
                self.assertLessEqual(mv,c+1e-11)

    def test_uncertified_can_be_certified_by_stronger_level(self):
        q,w=.625,.16
        v=energy(q,w)
        self.assertLess(.2,v)
        self.assertLess(v,.206)
        self.assertLess(.206,min(potential(ANGLE),SPEED**2/2))
        endq,endw,mq,mw,_=run(q,w)
        self.assertLess(max(mq/ANGLE,mw/SPEED),1)
        self.assertLess(math.hypot(endq,endw),1e-4)

    def test_in_box_can_leave_and_later_converge(self):
        q,w=.68,.5
        self.assertLess(q,ANGLE)
        self.assertLess(w,SPEED)
        self.assertGreater(lower_angle_at(q,w,.05),ANGLE)
        self.assertGreater(step(q,w,.05)[0],ANGLE)
        endq,endw,mq,_,_=run(q,w)
        self.assertGreater(mq,ANGLE)
        self.assertLess(math.hypot(endq,endw),1e-4)
        self.assertLess(energy(q,w),2)

    def test_outside_box_in_attraction_proof(self):
        q,w=.9,0.
        self.assertGreater(q,ANGLE)
        self.assertLess(energy(q,w),1)
        self.assertLess(math.hypot(*run(q,w)[:2]),1e-4)

    def test_level_choice_and_well_matter(self):
        self.assertLess(SPEED**2/2,.22)
        self.assertGreater(bound(.22)[1],SPEED)
        self.assertAlmostEqual(energy(2*math.pi,0),0,places=14)
        self.assertGreater(2*math.pi,math.pi)
        with self.assertRaises(ValueError):
            bound(2.)


def summary():
    print(f"Boundary energies: angle={potential(ANGLE):.9f} speed={SPEED**2/2:.9f}")
    for c in LEVELS:
        print(f"c={c:.2f}: angle_max={bound(c)[0]:.9f} speed_max={bound(c)[1]:.9f}")
    for label,q,w in (("A",.625,.16),("B",.68,.50),("C",.9,0.)):
        a,v,mq,mw,_=run(q,w)
        print(f"{label} V0={energy(q,w):.9f} max|q|={mq:.9f} max|w|={mw:.9f} end={math.hypot(a,v):.3g}")
    print(f"B certified lower q(0.05)={lower_angle_at(.68,.50,.05):.9f}")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    p.add_argument("--svg",type=Path)
    args=p.parse_args()
    if args.test:
        unittest.main(argv=["levels.py"],verbosity=2)
    else:
        summary()
        if args.svg:
            render(args.svg)
