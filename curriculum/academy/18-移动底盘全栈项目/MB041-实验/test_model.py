from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,unittest
from model import toy

class Tests(unittest.TestCase):
    def test_fixed_timeline(self):
        card=json.loads(Path(__file__).with_name('cases.json').read_text())
        rows=[toy(*row[1:]) for row in card]
        x=rows[0]
        self.assertEqual([r[1] for r in x],[None,0,0,3,3,3,None,None])
        self.assertEqual(x[1][2:8],(1,5,F(4,5),4,F(2,5),2))
        self.assertEqual(x[2][6:8],(F(3,5),3))
        self.assertEqual(x[3][6:8],(F(-7,10),F(5,2)))
        self.assertEqual(x[6][4:8],(0,0,F(-67,80),F(17,16)))
        self.assertEqual([r[1] for r in rows[1]],[None,None,None,3,3,3,3])
        self.assertTrue(all(r[4:8]==(0,0,0,0) for r in rows[2]))
    def test_step_closed_form(self):
        for d,age,v in product(range(5),range(5),(-3,-1,0,1,3)):
            for t,born,il,ir,a,b,x,y,c,z in toy([(0,v,0,d)],10,3,age):
                n=max(0,min(t,age)-d+1)
                expected=v*(1-F(1,2)**n)*F(1,2)**max(0,t-age)
                self.assertEqual((x,y,c,z),(expected,expected,expected,0))
    def test_saturation_geometry(self):
        for v,w in product(range(-6,7),repeat=2):
            row=toy([(0,v,w,0)],1,1,0)[0]
            a,b=row[4:6]
            u,e=(a+b)/2,(b-a)/2
            self.assertEqual(u*w,e*v)
            self.assertLessEqual(max(abs(a),abs(b)),4)
            if abs(v)+abs(w)>4:
                self.assertEqual(max(abs(a),abs(b)),4)
            else:self.assertEqual((u,e),(v,w))
    def test_bad_clock_slot(self):
        with self.assertRaises(ValueError):toy([(1,1,0,0)],4,2,2)
        with self.assertRaises(ValueError):toy([(0,1,0,0),(0,2,0,0)],4,2,2)
