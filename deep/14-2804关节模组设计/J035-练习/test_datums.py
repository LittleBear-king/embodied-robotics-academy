from math import atan, degrees
import unittest
from datums import A,B,C,A_HOLDOUT,INSTALL,CLAMP,frame,inspect,dot,cross


class DatumChecks(unittest.TestCase):
    def assertVec(self,a,b):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=9)

    def test_known_line_intersection_and_independent_slope(self):
        f=frame(A,B,C,(0,0,1))
        self.assertVec(f.origin,(10.02,12.03,0))
        self.assertVec(f.x,(1,0,0))
        self.assertAlmostEqual(f.b_tilt_deg,degrees(atan((.004**2+.002**2)**.5)))
        self.assertAlmostEqual(dot(cross(f.x,f.y),f.z),1)

    def test_holdout_failures_do_not_move_the_frame(self):
        f=frame(A,B,C,(0,0,1))
        s=inspect(f,A_HOLDOUT,INSTALL,CLAMP)
        self.assertAlmostEqual(s["held_plane_mm"],.03)
        self.assertEqual(s["plane_screen"],False)
        self.assertEqual(s["tilt_screen"],False)
        self.assertEqual(s["mount_screen"],[True,False])
        self.assertVec(s["mount_errors_mm"],[0,.15])

    def test_nondatum_clamp_cannot_steer_alignment(self):
        f=frame(A,B,C,(0,0,1))
        s=inspect(f,A_HOLDOUT,INSTALL,CLAMP)
        moved=inspect(f,A_HOLDOUT,INSTALL,((0,0,2),(0,31,2)))
        self.assertEqual(s["mount_errors_mm"],moved["mount_errors_mm"])
        self.assertEqual((s["clamp_span_mm"],moved["clamp_span_mm"]),(30,31))

    def test_proper_rotation_and_translation(self):
        def r(v): return (v[2],v[0],v[1])
        def t(v):
            x,y,z=r(v)
            return x+101,y-57,z+30
        f=frame(A,B,C,(0,0,1))
        other=frame(tuple(map(t,A)),tuple(map(t,B)),t(C),r((0,0,1)))
        self.assertVec(other.origin,t(f.origin))
        self.assertVec(other.x,r(f.x))
        self.assertVec(other.local(t(INSTALL[0])),f.local(INSTALL[0]))
        self.assertAlmostEqual(other.b_tilt_deg,f.b_tilt_deg)

    def test_reordering_landmarks_and_secondary_not_realigning_z(self):
        f=frame((A[0],A[2],A[1]),B[::-1],C,(0,0,1))
        self.assertVec(f.z,(0,0,1))
        self.assertGreater(f.b_tilt_deg,.2)
        self.assertVec(f.local(B[0]),(.02,-.01,5))

    def test_degenerate_inputs_are_not_valid_registrations(self):
        for a,b,c,h in ((A,(B[0],B[0]),C,(0,0,1)),
                        (A,((1,2,3),(2,2,3)),C,(0,0,1)),
                        (A,B,(10.02,12.03,50),(0,0,1)),
                        ((A[0],A[1],(20,0,0)),B,C,(0,0,1)),
                        (A,B,C,(1,0,0))):
            with self.assertRaises(ValueError):
                frame(a,b,c,h)
