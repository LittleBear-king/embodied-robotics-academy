from itertools import product
import unittest
from layout import Segment, contained, inspect

def s(name="d",phase="early",run=64,mem=4,load=0,disk=4,kind="copy"):
    return Segment(name,phase,kind,run,mem,load,disk)

class Layout(unittest.TestCase):
    def test_membership_grid(self):
        for base,n in product(range(129),range(5)):
            footprint=set(range(base,base+n))
            expected=bool(n and footprint <= set(range(64,80)))
            self.assertEqual(contained(base,n,64,80),expected)
        self.assertFalse(contained(127,2,0,128))
        self.assertTrue(contained(127,1,0,128))

    def test_stage_and_hole(self):
        self.assertEqual(inspect([s(run=84)]),("d:run",))
        self.assertEqual(inspect([s(run=84,phase="late")]),())
        self.assertEqual(inspect([s(run=78,phase="late")]),("d:run",))

    def test_bytes_placement(self):
        self.assertEqual(inspect([s(load=30)]),("d:load",))
        self.assertEqual(inspect([s(mem=2,disk=4)]),("d:shape",))
        self.assertEqual(inspect([s(kind="zero",load=None,disk=0)]),())
        self.assertEqual(inspect([s(kind="zero",load=None,disk=1)]),("d:shape",))
        self.assertEqual(inspect([s(kind="resident",run=8,load=8)]),())
        self.assertEqual(inspect([s(kind="resident",run=8,load=12)]),("d:shape",))

    def test_overlap_and_reuse(self):
        self.assertEqual(inspect([s("a"),s("b",run=67)]),("a+b:overlap",))
        self.assertEqual(inspect([s("a"),s("b",run=68)]),())
        self.assertEqual(inspect([s("a"),s("b",phase="late")]),())
        with self.assertRaises(ValueError):
            inspect([s(),s()])
