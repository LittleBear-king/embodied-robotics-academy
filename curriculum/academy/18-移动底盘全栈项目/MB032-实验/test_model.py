import unittest
from itertools import product
from fractions import Fraction as F
from pathlib import Path
import json
from model import arc, infer, execute

class Test(unittest.TestCase):
    def test_fixed(self):
        cards=json.loads(Path(__file__).with_name('cases.json').read_text())
        want=[
          ['2','4','curve','3','1','3','left'],
          ['4','2','curve','3','-1','-3','right'],
          ['-2','-4','curve','-3','-1','3','left'],
          ['0','2','curve','1','1','1','left'],
          ['-1/2','3/2','curve','1/2','1','1/2','left'],
          ['-1','1','pivot','0','1','0','tie'],
          ['3','3','straight','3','0',None,None],
          ['0','0','stationary','0','0',None,None]]
        self.assertEqual([execute(*row) for _,*row in cards],want)

    def test_quarter_turn_chords(self):
        for h,R,w in product(map(F,('1/4','1','3/2')),range(-5,6),(-3,-1,1,3)):
            l,r=arc(2*h,R,w)
            # At a positive quarter-turn, (0,y) rotates about (0,R)
            # to (R-y,R). The x chord component equals signed radius.
            for y,s in ((h,l),(-h,r)):
                old=(F(0),F(y))
                new=(R-y,F(R))
                dx,dy=new[0]-old[0],new[1]-old[1]
                self.assertEqual(s*dx,w*dx*dx)
                self.assertEqual(s*dy,w*dx*dy)
                self.assertEqual(2*s*s,w*w*(dx*dx+dy*dy))
                if dx==0: self.assertEqual(s,0)
            self.assertEqual(infer(2*h,l,r)[3],R)

    def test_reflections(self):
        for R,w in product(map(F,('0','1/2','1','2')),(-1,1)):
            l,r=arc(2,R,w)
            self.assertEqual(arc(2,-R,-w),(r,l))
            self.assertEqual(arc(2,R,-w),(-l,-r))
        for n in range(2,20):
            z=F(1,n)
            self.assertEqual(arc(2,z,1),(-1+z,1+z))
            self.assertEqual(arc(2,n,F(1,n)),(1-z,1+z))

    def test_reject(self):
        for b in (0,-1):
            with self.assertRaises(ValueError): arc(b,1,1)
            with self.assertRaises(ValueError): infer(b,1,2)
        with self.assertRaises(ValueError): arc(1,0,0)
        with self.assertRaises(ValueError): execute(1,'straight',0)
