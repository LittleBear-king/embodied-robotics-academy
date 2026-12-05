import unittest,json
from itertools import product
from pathlib import Path
from fractions import Fraction as F
from model import solve,features

class Test(unittest.TestCase):
    def test_cards(self):
        book=json.loads(Path(__file__).with_name('cases.json').read_text())
        r=[solve(features(c)) for c in book.values()]
        self.assertEqual(r,[
          (1,'family',None),(1,'family',None),(2,'unique',(2,2)),
          (2,'unique',(F(3,2),F(5,2))),(2,'unique',(F(3,2),F(5,2))),
          (1,'inconsistent',None),(0,'family',None)])
    def test_null_family(self):
        for d in range(-7,8):
            a,b=F(2)+F(d,8),F(2)-F(d,8)
            self.assertGreater(min(a,b),0)
            self.assertEqual([(n*a+n*b)/2 for n in (2,4,-2)],[4,8,-4])
            self.assertEqual(b-a,-F(d,4))
    def test_minor(self):
        for j in product(range(-2,3),repeat=4):
            a,b,c,d=j
            x,y=F(3,2),F(5,2)
            p,q=a*x+b*y,c*x+d*y
            n,tag,z=solve([[a,b,p],[c,d,q]])
            det=a*d-b*c
            if det:
                self.assertEqual((n,tag,z),(2,'unique',((p*d-b*q)/det,(a*q-p*c)/det)))
            else:
                self.assertEqual((n,tag,z),(int(any(j)),'family',None))
    def test_contradiction(self):
        self.assertEqual(solve([[0,0,1]]),(0,'inconsistent',None))
        self.assertEqual(solve([[1,1,1],[1,-1,0],[2,2,3]]),(2,'inconsistent',None))
        with self.assertRaises(ValueError): features({'track':0,'samples':[]})
        with self.assertRaises(ValueError): features({'track':1,'samples':[['world_x',1,1,1]]})
