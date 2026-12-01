"""Offline algebra exercise: known relative pose, no images/devices."""
import math
import sys
import unittest
from collections import Counter

POINTS=((.2,.1,2.), (-.3,.2,4.), (.4,-.25,10.), (.5,.3,50.))
CASES={"translated": (.4,.25), "pure_rotation": (0.,.25), "weak": (.015,.25)}


def align(ray,angle):
    x,y,z=ray
    c,s=math.cos(angle),math.sin(angle)
    return (c*x+s*z,y,-s*x+c*z)


def observation(point,baseline,angle):
    x,y,z=point
    c,s=math.cos(angle),math.sin(angle)
    # World -> second local x/z via explicit inverse projection.
    h=c*(x-baseline)-s*z
    w=s*(x-baseline)+c*z
    return ((x/z,y/z),(h/w,y/w))


def solve(ray_a,ray_b,baseline,angle,min_disp=.01):
    if baseline==0:
        return None,"no_baseline"
    x,y,z=align((*ray_b,1.),angle)
    if z<=0:
        return None,"invalid_ray"
    disp=ray_a[0]-x/z
    if abs(disp)<min_disp:
        return None,"weak_disparity"
    depth=baseline/disp
    if depth<=0:
        return None,"behind"
    p=(depth*ray_a[0],depth*ray_a[1],depth)
    expected=observation(p,baseline,angle)[1]
    if max(abs(a-b) for a,b in zip(expected,ray_b,strict=True))>1e-8:
        return None,"inconsistent"
    return p,"valid"


def run(name,scale=1):
    b,a=CASES[name]
    return [(truth,*solve(*observation(truth,b,a),b*scale,a)) for truth in POINTS]


class Tests(unittest.TestCase):
    def test_manual_rectified(self):
        p,status=solve((.25,.1),(.05,.1),.4,0)
        self.assertEqual(status,"valid")
        self.assertEqual(p,(.5,.2,2.))

    def test_counts(self):
        expected={"translated":{"valid":3,"weak_disparity":1},
                  "pure_rotation":{"no_baseline":4},"weak":{"weak_disparity":4}}
        for k in CASES:
            self.assertEqual(Counter(status for _,_,status in run(k)),expected[k])

    def test_recover_and_rescale(self):
        for a,b in zip(run("translated"),run("translated",3),strict=True):
            if a[1] is None:
                self.assertIsNone(b[1])
                continue
            for truth,p,q in zip(a[0],a[1],b[1],strict=True):
                self.assertAlmostEqual(truth,p)
                self.assertAlmostEqual(q,3*p)
            q0,q1=observation(a[1],.4,.25),observation(b[1],1.2,.25)
            for w0,w1 in zip(q0,q1,strict=True):
                for x,y in zip(w0,w1,strict=True):
                    self.assertAlmostEqual(x,y)

    def test_rotation_pixel_motion_without_translation(self):
        a,b=observation(POINTS[0],0,.25)
        self.assertGreater(abs(a[0]-b[0]),.2)
        ray=align((*b,1),.25)
        self.assertAlmostEqual(a[0],ray[0]/ray[2])
        self.assertIsNone(solve(a,b,0,.25)[0])

    def test_behind_and_bad_match(self):
        self.assertEqual(solve((0.,0.),(.1,0.),.4,0)[1],"behind")
        self.assertEqual(solve((0.,0.),(-.1,.2),.4,0)[1],"inconsistent")


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for case in CASES:
            rows=run(case)
            print(case, dict(Counter(s for _,_,s in rows)), "total",len(rows))
    else:
        raise SystemExit("usage: triangulate.py [--test]")
