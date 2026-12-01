"""2-DoF known-landmark pose search, not a general PnP solver."""
import math
import sys
import unittest

TRUE = (.25, .04)
OTHER = (1.25, .03)
NOMINAL = ((-1.,.3,2.),(.6,-.2,3.),(2.,.7,5.),(-.6,.4,7.))
FAR = ((-.3,.1,98.),(.2,-.2,99.),(.7,.4,100.),(-.5,.3,101.))


def render(point, pose):
    x,y,z=point
    t,a=pose
    c,s=math.cos(a), math.sin(a)
    w=s*(x-t)+c*z
    if w<=0:
        return None
    return ((c*(x-t)-s*z)/w,y/w)


def cost(points, observed, pose):
    errors = []
    for p,o in zip(points,observed,strict=True):
        q=render(p,pose)
        if q is None:
            return math.inf
        errors.extend((q[0]-o[0],q[1]-o[1]))
    if not errors:
        return math.inf
    return math.sqrt(sum(r*r for r in errors)/len(errors))


def search(points, obs):
    if not points:
        return None, None
    trial = [(cost(points,obs,(i*.25,j*.01)),i*.25,j*.01)
             for i in range(9) for j in range(-12,13)]
    loss,x,a=min(trial)
    return ((x,a),loss) if math.isfinite(loss) else (None,None)


def fixture(case):
    if case=="nominal":
        p,pose=NOMINAL,TRUE
    elif case=="far_clean":
        p,pose=FAR,TRUE
    elif case=="far_bias":
        # Minimal adversarial-to-identifiability synthetic perturbation,
        # exactly the observation difference induced by a nearby image fit
        # but a very different camera-center location.
        p,pose=FAR,OTHER
    else:
        raise ValueError(case)
    return p,[render(q,pose) for q in p]


class Tests(unittest.TestCase):
    def test_hand_zero_yaw(self):
        self.assertEqual(render((2,1,4),(1,0)),(.25,.25))
        self.assertIsNone(render((2,1,-4),(1,0)))

    def test_clean(self):
        for case in ("nominal","far_clean"):
            p,z=fixture(case)
            self.assertEqual(search(p,z),(TRUE,0))

    def test_weak_fit_independent_truth(self):
        p,z=fixture("far_bias")
        chosen,loss=search(p,z)
        self.assertEqual((chosen,loss),(OTHER,0))
        self.assertEqual(abs(chosen[0]-TRUE[0]),1.)
        self.assertLess(cost(p,z,TRUE),.0002)
        saved_reference=((1.,.3,2.5),)
        q=[render(saved_reference[0],TRUE)]
        self.assertGreater(cost(saved_reference,q,chosen),.2)

    def test_same_pose_difference_visible_in_nominal(self):
        self.assertGreater(cost(NOMINAL,fixture("nominal")[1],OTHER),.12)

    def test_missing_and_invalid(self):
        self.assertEqual(search((),()),(None,None))
        self.assertEqual(search(((2,1,-4),),((0,0),)),(None,None))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for k in ("nominal","far_clean","far_bias"):
            p,o=fixture(k)
            h,loss=search(p,o)
            print(k,"pose",h,"fit_rms",loss,"true_pose_rms",cost(p,o,TRUE),
                  "center_error",abs(h[0]-TRUE[0]),"angle_error",abs(h[1]-TRUE[1]))
    else:
        raise SystemExit("usage: landmark_pose.py [--test]")
