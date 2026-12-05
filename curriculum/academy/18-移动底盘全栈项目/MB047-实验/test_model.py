from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,unittest
from model import paired,window

class Tests(unittest.TestCase):
    def test_fixed(self):
        c=json.loads(Path(__file__).with_name('cases.json').read_text())
        found=[[window(paired(v),v['rate'],q) for q in v['queries']] for v in c.values()]
        self.assertEqual(found,[[('bounded',(7,9)),('bounded',(F(19,2),F(23,2))),
                                  ('bounded',(14,F(35,2)))],[('bounded',(F(23,2),F(23,2)))],
                                [('inconsistent',None)],[('unknown_delay',None)]])
    def test_two_anchors_oracle(self):
        # Project by offset at first anchor and difference; closed formula
        # for the second interval and midpoint without polygon enumeration.
        for a,b,l,h in product(range(3),range(3),range(3),range(3)):
            l0,h0=F(a),F(a+2+l)
            l1,h1=F(2+b),F(4+b+h)
            dmin,dmax=F(2),F(4)
            left=max(l0,l1-dmax)
            right=min(h0,h1-dmin)
            band=[(0,l0,h0),(2,l1,h1)]
            if left>right:
                self.assertEqual(window(band,(1,2),1),('inconsistent',None))
                continue
            lower=(left+max(l1,left+dmin))/2
            upper=(right+min(h1,right+dmax))/2
            self.assertEqual(window(band,(1,2),1),('bounded',(lower,upper)))
    def test_clock_identity(self):
        b={'board':[['s','be',1,0]],'host':[['s','be',2,'he',5,0,1]]}
        with self.assertRaises(ValueError):paired(b)
        b={'board':[['s','b0',1,0],['s','b1',1,0]],'host':[['s','b0',1,'h',5,0,1],['s','b1',1,'h',10,0,1]]}
        with self.assertRaises(ValueError):paired(b)
        b={'board':[['s','b',1,0]],'host':[['s','b',1,'h',5,0,1],['s','b',1,'h',6,0,1]]}
        with self.assertRaises(ValueError):paired(b)
    def test_shift_and_near_equality(self):
        B=[(0,7,9),(4,12,14)]
        w=window(B,(1,2),6)
        t=window([(k,l+9,h+9) for k,l,h in B],(1,2),6)
        self.assertEqual(t,('bounded',tuple(i+9 for i in w[1])))
        B=[(0,3,3)]
        self.assertEqual(window(B,(1,1),0),('bounded',(3,3)))
