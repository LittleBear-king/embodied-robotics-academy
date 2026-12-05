from fractions import Fraction as F
from pathlib import Path
from itertools import product
import unittest,json
from model import design,reduce

class Tests(unittest.TestCase):
    def test_fixed(self):
        cards=json.loads(Path(__file__).with_name('cases.json').read_text())
        actual=[reduce(design(card)) for card in cards.values()]
        self.assertEqual(actual,[
          (2,'family',None),(2,'family',None),(2,'family',None),
          (2,'family',None),(3,'unique',(2,F(1,2),2)),
          (3,'contradiction',None),(3,'inadmissible',(2,F(1,2),-2))])
    def test_mirror_split_oracle(self):
        for l,r,b,p,q in product((F(3,2),F(2),F(5,2)),(F(3,2),F(2),F(5,2)),
                                   (F(1),F(2),F(3)),(F(2),F(3)),(F(-1),F(-1,2),F(1,2),F(1))):
            # Generate ideal observations from each wheel's distance, not matrix rows.
            def sample(a,c):
                dl,dr=a*l,c*r
                return [a,c,(dl+dr)/2,(dr-dl)/b]
            plus,minus=sample(p-q,p+q),sample(p+q,p-q)
            answer=reduce(design([sample(1,1),plus,minus]))
            m=(plus[2]+minus[2])/(2*p)
            d=(plus[2]-minus[2])/(2*q)
            B=4*q*m/(plus[3]-minus[3])
            self.assertEqual((m-d,m+d,B),(l,r,b))
            self.assertEqual(answer,(3,'unique',(m,d,B)))
    def test_repeat_invariance(self):
        card=[[2,4,F(13,2),F(7,2)]]
        self.assertEqual(reduce(design(card)),reduce(design(card+[
          [-2,-4,F(-13,2),F(-7,2)],[4,8,13,7]])))
    def test_held_out(self):
        cards=json.loads(Path(__file__).with_name('cases.json').read_text())
        _,_,(m,d,b)=reduce(design(cards['straight_and_mirror']))
        left,right=-1,5
        dl,dr=left*(m-d),right*(m+d)
        self.assertEqual(((dl+dr)/2,(dr-dl)/b),(F(11,2),7))
        with self.assertRaises(ValueError):reduce([[1,2,3]])
