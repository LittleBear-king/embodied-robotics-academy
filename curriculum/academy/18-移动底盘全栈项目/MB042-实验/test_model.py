from fractions import Fraction as F
import json,unittest
from pathlib import Path
from itertools import product
from model import replay

class Test(unittest.TestCase):
    def test_fixed(self):
        c=json.loads(Path(__file__).with_name('cases.json').read_text())
        rows=[list(replay(p)) for p in c.values()]
        self.assertEqual(rows[0][-1][-2:],(F(-1,2),F(3,2)))
        self.assertEqual(rows[1][-1][-2:],(F(3,2),F(7,2)))
        self.assertEqual([(r[2],r[4],r[5]) for r in rows[2]],[
           ('anchor',0,None),('order_or_short',0,None),('integrated',F(1,4),F(33,4)),
           ('order_or_short',F(1,4),None),('integrated',F(17,4),F(33,4)),
           ('gap',F(17,4),None),('gap',F(17,4),None),('integrated',F(33,4),F(33,4)),
           ('anchor',0,None),('older_era',0,None),('integrated',3,3)])
    def test_rectangle_area_oracle(self):
        for a,b,c,e0,e1 in product((F(1,4),F(1,2),F(1),F(2)),(F(1,4),F(1,2),F(1),F(2)),
                                   (F(1,4),F(1,2),F(1),F(2)),(-2,0,2),(-2,0,2)):
            t=a+b+c
            samples=[['x',0,e0,True],['x',a,e1,True],['x',a+b,-1,True],['x',t,3,True]]
            # Independent unit grid: integrate exactly by subdividing the
            # held trace, then sum using geometric midpoints.
            h=F(1,4)
            mid=[i*h+h/2 for i in range(int(t/h))]
            expected=sum((e0 if u<a else e1 if u<a+b else -1)*h for u in mid)/2
            self.assertEqual(list(replay(samples))[-1][-2:],(expected,6+expected))
    def test_subdivision(self):
        for e in (-5,0,2):
            coarse=[['x',0,e,True],['x',2,4,True]]
            fine=[['x',i*F(1,4),e if i<8 else 4,True] for i in range(9)]
            self.assertEqual(list(replay(coarse))[-1][-2:],list(replay(fine))[-1][-2:])
    def test_bad_metadata(self):
        with self.assertRaises(ValueError):list(replay([],lo=0))
        with self.assertRaises(ValueError):list(replay([['x',0,0,1]]))
