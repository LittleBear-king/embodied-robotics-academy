from fractions import Fraction as F
from unittest import TestCase
from tensor import CM, ID, ROT, SHIFT, at_origin, cloud, direct, mv, orient, transpose


class TensorTest(TestCase):
    def test_direct_cloud_in_both_frames(self):
        p=cloud()
        self.assertEqual(sum(m for m,_ in p),5)
        self.assertEqual(direct(p),CM)
        world=[(m,tuple(a+b for a,b in zip(mv(ROT,r),SHIFT))) for m,r in p]
        self.assertEqual(direct(world),at_origin(orient(CM,ROT),F(5),SHIFT))

    def test_known_cross_terms(self):
        x=orient(CM,ROT)
        self.assertEqual(x[0][1],F(-12,25))
        y=at_origin(x,F(5),SHIFT)
        self.assertEqual(y[0][1],F(-262,25))
        self.assertEqual(y[2][2],29)

    def test_rotation_trace_preserved_then_shift_changes_trace(self):
        a=orient(CM,ROT)
        self.assertEqual(sum(a[i][i] for i in range(3)),9)
        b=at_origin(a,F(5),SHIFT)
        self.assertEqual(sum(b[i][i] for i in range(3)),59)

    def test_inverse_rotation(self):
        self.assertEqual(orient(orient(CM,ROT),transpose(ROT)),CM)

    def test_square_length_unit_factor(self):
        cm_mm=tuple(tuple(x*10**6 for x in row) for row in CM)
        result_mm=at_origin(orient(cm_mm,ROT),F(5),tuple(x*1000 for x in SHIFT))
        self.assertEqual(tuple(tuple(x/10**6 for x in row) for row in result_mm),
                         at_origin(orient(CM,ROT),F(5),SHIFT))

    def test_improper_and_nonpositive_mass_refused(self):
        with self.assertRaises(ValueError):
            orient(CM,((1,0,0),(0,1,0),(0,0,-1)))
        with self.assertRaises(ValueError):
            at_origin(CM,F(0),SHIFT)
