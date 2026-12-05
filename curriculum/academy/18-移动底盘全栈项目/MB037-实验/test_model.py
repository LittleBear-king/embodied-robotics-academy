import unittest,json
from fractions import Fraction as F
from pathlib import Path
from itertools import product
from model import fit,design

class Tests(unittest.TestCase):
    def test_cards(self):
        cards=json.loads(Path(__file__).with_name('cases.json').read_text())
        r=[fit(design(c)) for c in cards.values()]
        self.assertEqual(r[0],('fit',(F(3,2),F(27,10)),(F(-2,5),F(4,5),F(-4,5),F(8,5)),4))
        self.assertEqual(r[0],r[1])
        self.assertEqual(r[2],('underdetermined',None,(),None))
        self.assertEqual(r[3][:2],('domain_fail',(-1,2)))
        self.assertEqual(r[3][3],0)

    def test_group_means_oracle(self):
        for i,j,k,l in product(range(1,5),repeat=4):
            rows=[(F(1),F(1),F(3),F(i,5)),(F(1),F(1),F(5),F(j,5)),
                  (F(-1),F(1),F(-2),F(k,5)),(F(-1),F(1),F(1),F(l,5))]
            u=F(3*j*j+5*i*i,j*j+i*i)
            v=F(-2*l*l+k*k,l*l+k*k)
            status,(x,y),r,cost=fit(rows)
            self.assertEqual((x+y,y-x),(u,v))
            # Check zero weighted gradient and stricter objective for nonzero shifts.
            for column in (0,1):
                self.assertEqual(sum(row[column]*z/row[3] for row,z in zip(rows,r)),0)
            for dx,dy in ((F(1,7),F(0)),(F(0),F(-1,7)),(F(1,4),F(-1,4))):
                self.assertGreater(sum(((yy-a*(x+dx)-b*(y+dy))/q)**2 for a,b,yy,q in rows),cost)

    def test_holdout(self):
        c=json.loads(Path(__file__).with_name('cases.json').read_text())['base']
        _,(x,z),_,_=fit(design(c))
        # Independent two wheel distances for a withheld input.
        l,r=3*x,z
        self.assertEqual(((r+l)/2,(r-l)/2),(F(18,5),F(-9,10)))

    def test_bad_contract(self):
        for row in (['yaw',2,2,1,1,'m'],['travel',1,1,2,0,'m']):
            with self.assertRaises(ValueError): design({'track_m':2,'samples':[row]})
        with self.assertRaises(ValueError): design({'track_m':0,'samples':[]})
