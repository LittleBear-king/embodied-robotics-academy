from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,unittest
from model import replay,first_release

class Test(unittest.TestCase):
    def test_release(self):
        book=json.loads(Path(__file__).with_name('cases.json').read_text())
        card=[(e,h) for n,e,h in book['segments'] for _ in range(n)]
        a,b=(list(replay(card,back=k)) for k in (0,F(1,2)))
        self.assertEqual((a[6][3],b[6][3]),(12,F(63,16)))
        self.assertEqual((a[6][5],b[6][5]),(1,1))
        self.assertEqual((first_release(a,6),first_release(b,6)),(17,8))
        self.assertEqual((a[17][5],b[8][5]),(F(1,2),F(7,64)))
    def test_frozen_face_oracle(self):
        for sign,e,h,g in product((-1,1),(2,3,4),(F(1,4),F(1,2),F(1)),
                                  (F(1,4),F(1,2),F(1))):
            e*=sign
            Istar=F(sign)-F(e,2)+F(e)/g
            for n,row in enumerate(replay([(e,h)]*12,back=g)):
                expected=Istar*(1-(1-h*g)**n)
                self.assertEqual((row[3],row[5]),(expected,sign))
    def test_unsaturated_and_mirror(self):
        card=[(F(1,10),F(1,2)),(F(-1,10),1),(0,1)]
        self.assertEqual(list(replay(card)),list(replay(card,back=1)))
        expected=[(e,1) for e in (2,2,2,-1,-1,-1)]
        a=list(replay(expected,back=F(1,2)))
        b=list(replay([(-e,h) for e,h in expected],back=F(1,2)))
        self.assertEqual([r[2:] for r in b],[(h,-I,-u,-v,-d,-n) for k,e,h,I,u,v,d,n in a])
    def test_contracts(self):
        for h in (0,-1):
            with self.assertRaises(ValueError):list(replay([(2,h)]))
        with self.assertRaises(ValueError):list(replay([],gate=(1,1)))
