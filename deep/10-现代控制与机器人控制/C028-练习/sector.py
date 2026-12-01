"""Deterministic synthetic saturation and PI examples, no equipment access."""
import argparse
import math
import unittest
from pathlib import Path


def sat(v, high=1.):
    return max(-high,min(high,v))


def run(mode,h=.005, first=8., last=20.):
    if mode not in ("plain","conditional","backcalc"):
        raise ValueError(mode)
    x=z=0.
    for k in range(round(last/h)+1):
        t=k*h
        r=2. if k<round(first/h) else .4
        e=r-x
        v=1.2*e+z
        u=sat(v)
        yield t,x,z,v,u,r
        x+=-math.expm1(-h)*(u-x)
        dz=.9*e
        if mode=="conditional" and ((v>1 and dz>0) or (v< -1 and dz<0)):
            dz=0.
        if mode=="backcalc":
            dz+=2*(u-v)
        z+=h*dz


def clear_time(rows,start=8.):
    return next(t for t,x,z,v,u,r in rows if t>=start and abs(v)<=1.)


def svg(path):
    def p(v,f):
        return 310+82*v,200-118*f

    def poly(points,color,width):
        s=' '.join(f'{x:.3f},{y:.3f}' for x,y in (p(*z) for z in points))
        return f'<polyline points="{s}" fill="none" stroke="{color}" stroke-width="{width}"/>'

    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 400">',
         '<title>Symmetric saturation inside sector [0,1]</title>',
         '<rect width="620" height="400" fill="white"/>',
         '<text x="22" y="27" font-size="17">u = sat(v): product u(v-u) nonnegative</text>',
         '<polygon points="310,200 556,200 556,34.8 424.8,34.8" fill="#ddebf7"/>',
         '<polygon points="310,200 64,200 64,365.2 195.2,365.2" fill="#ddebf7"/>',
         poly([(-3,0),(3,0)],'#888',1),poly([(0,-1.4),(0,1.4)],'#888',1),
         poly([(-1.4,-1.4),(1.4,1.4)],'#9b57b3',2),
         poly([(-3,-1),(-1,-1),(1,1),(3,1)],'#12685e',3),
         '<text x="565" y="218">v</text><text x="321" y="50">u</text>',
         '<text x="392" y="75" fill="#9b57b3">u=v</text>',
         '<text x="493" y="72" fill="#12685e">u=sat(v)</text></svg>']
    with path.open('x',encoding='utf-8') as f:
        f.write('\n'.join(out)+'\n')


class Checks(unittest.TestCase):
    def test_sector_and_monotone_incremental_gain(self):
        xs=[i/20 for i in range(-120,121)]
        for v in xs:
            u=sat(v)
            self.assertGreaterEqual(u*(v-u),-1e-14)
            self.assertLessEqual(abs(u),1.)
        for i,a in enumerate(xs):
            for b in xs[i+1::7]:
                s=(sat(b)-sat(a))/(b-a)
                self.assertGreaterEqual(s,0.)
                self.assertLessEqual(s,1.+1e-14)

    def test_common_linear_extrapolation_can_fail_sector(self):
        for v in (-2.,2.):
            u=1.2*v
            self.assertLess(u*(v-u),0.)
        self.assertEqual(sat(5.),sat(2.))

    def test_plant_stays_bounded_but_plain_integrator_winds_up(self):
        rows=list(run("plain"))
        self.assertTrue(all(abs(x)<=1. for _,x,*_ in rows))
        t,x,z,v,u,r=rows[1600]
        self.assertEqual((t,r),(8.,.4))
        self.assertGreater(z,7.)
        self.assertGreater(v,6.)
        self.assertEqual(u,1.)

    def test_conditional_integrator_clears_earlier(self):
        plain=list(run("plain"))
        cond=list(run("conditional"))
        self.assertGreater(clear_time(plain)-clear_time(cond),7.)
        self.assertLess(abs(cond[-1][1]-.4),.001)
        self.assertGreater(abs(plain[-1][1]-.4),.05)

    def test_backcalculation_clears_and_tracks(self):
        back=list(run("backcalc"))
        self.assertLess(clear_time(back),8.01)
        self.assertLess(abs(back[-1][1]-.4),.001)
        self.assertLess(abs(back[1600][2]),1.)

    def test_behavior_survives_halved_time_step(self):
        for mode in ("plain","conditional","backcalc"):
            coarse=list(run(mode))
            fine=list(run(mode,h=.0025))
            self.assertLess(abs(clear_time(coarse)-clear_time(fine)),.04)
            self.assertLess(abs(coarse[-1][1]-fine[-1][1]),.003)


def demo():
    for mode in ("plain","conditional","backcalc"):
        rows=list(run(mode))
        _,x,z,v,u,r=rows[1600]
        print(f"{mode}: at switch x={x:.8f} z={z:.8f} v={v:.8f} u={u:.8f} "
              f"clear={clear_time(rows):.3f} x(20)={rows[-1][1]:.8f}")


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--test',action='store_true')
    p.add_argument('--svg',type=Path)
    args=p.parse_args()
    if args.test:
        unittest.main(argv=['sector.py'],verbosity=2)
    else:
        demo()
        if args.svg:
            svg(args.svg)
