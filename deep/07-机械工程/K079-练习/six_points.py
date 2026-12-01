"""Fictional sign/offset dictionary, no calls to joints, devices or controllers."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import math
import sys
import unittest

@dataclass(frozen=True)
class Map:
    side:str
    model:str
    offset:int
    sign:int
    pitch:Q=Q(1,100)
    window:tuple=(Q(-7,20),Q(7,20))

LEFT=Map("left","paper-r1",100,1)
RIGHT=Map("right","paper-r1",200,-1)
SAMPLES=((LEFT,80,Q(-1,5)),(LEFT,100,Q(0)),(LEFT,120,Q(1,5)),
         (RIGHT,180,Q(1,5)),(RIGHT,200,Q(0)),(RIGHT,220,Q(-1,5)))

def project(row,raw,scope):
    if not isinstance(row.pitch,Q) or row.pitch<=0 or row.sign not in (-1,1):
        raise ValueError("monotonic sign and exact toy scale required")
    if scope!=(row.side,row.model) or type(raw)!=int: return None
    if len(row.window)!=2 or row.window[0]>row.window[1]: raise ValueError("invalid window")
    result=(raw-row.offset)*row.sign*row.pitch
    return result if row.window[0]<=result<=row.window[1] else None

def marker(side,q):
    v=1 if side=="left" else -1
    return v*math.cos(q),v*math.sin(q)

class Tests(unittest.TestCase):
    def test_independent_six_reference_points(self):
        for r,raw,q in SAMPLES: self.assertEqual(project(r,raw,(r.side,r.model)),q)
    def test_zeros_can_match_while_wrong_sign_exposed(self):
        bad=replace(RIGHT,sign=1)
        self.assertEqual(project(bad,200,("right","paper-r1")),0)
        self.assertNotEqual(project(bad,220,("right","paper-r1")),Q(-1,5))
    def test_no_clip_at_upper_range(self):
        self.assertEqual(project(LEFT,135,("left","paper-r1")),Q(7,20))
        self.assertIsNone(project(LEFT,136,("left","paper-r1")))
    def test_scope_and_integer(self):
        for key,raw in [(("right","paper-r1"),100),(("left","paper-r2"),100),(("left","paper-r1"),100.0)]:
            self.assertIsNone(project(LEFT,raw,key))
    def test_symmetry_in_marker_is_different_from_angle_sign(self):
        a=marker("left",Q(1,5))
        b=marker("right",Q(-1,5))
        self.assertAlmostEqual(a[0],-b[0])
        self.assertAlmostEqual(a[1],b[1])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for r,raw,expected in SAMPLES:
            q=project(r,raw,(r.side,r.model))
            print(r.side,raw,str(q),tuple(round(v,6) for v in marker(r.side,q)))
        print("Synthetic geometrical witness, not a real calibration or controlling action.")
    else: sys.exit("use --test or no argument")
