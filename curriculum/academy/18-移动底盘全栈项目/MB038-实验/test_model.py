from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json, unittest
from model import normalize,evaluate,contrast_cells

class Tests(unittest.TestCase):
    def test_fixed(self):
        book=json.loads(Path(__file__).with_name('cases.json').read_text())
        rows=normalize(book['rows'])
        result={k:evaluate(rows,t,h,m) for k,t,h,m in book['splits']}
        self.assertEqual(result['within'],('tested',(2,2),((('A','light'),1,0,0,'pass'),)))
        self.assertEqual(result['floor_holdout'][2],((('B','heavy'),1,F(3,2),F(1,2),'fail'),(('B','light'),1,1,0,'fail')))
        self.assertEqual(result['load_holdout'][2],((('A','heavy'),1,F(1,2),F(1,2),'fail'),(('B','heavy'),1,F(3,2),F(1,2),'fail')))
        self.assertEqual(result['cell_holdout'],('tested',(F(11,6),F(5,3)),((('B','heavy'),1,1,F(2,3),'fail'),)))
        self.assertEqual(result['not_floor_holdout'],('leakage',None,()))
        self.assertEqual(contrast_cells(rows),(True,True))
        self.assertEqual(contrast_cells({k:rows[k] for k in ('al0','bh0')}),(False,False))

    def test_slip_oracle(self):
        for e,d,x,y in product(range(3),range(3),range(-2,3),range(-2,3)):
            # Unit independent wheel loss oracle. Positive factors only.
            e,d=F(e,4),F(d,4)
            # true radii both 2; alternative zero-slip radii explain the same cell.
            u,v=x*(2-e),y*(2-d)
            s,w=(u+v)/2,(v-u)/2
            rows=normalize([('k','s0','A','lo',1,1,2,0),('h','s1','B','lo',x,y,s,w)])
            ep=e*x
            eq=d*y
            ex,ey=abs(ep+eq)/2,abs(ep-eq)/2
            outcome='pass' if max(ex,ey)<=F(1,4) else 'fail'
            self.assertEqual(evaluate(rows,['k'],['h'],'floor')[2],
                             ((('B','lo'),1,ex,ey,outcome),))

    def test_integrity(self):
        with self.assertRaises(ValueError):
            normalize([('x','same','A','L',1,1,1,0),('y','same','B','L',1,1,1,0)])
        rows=normalize([('x','s1','A','L',0,1,1,1),('y','s2','B','L',1,1,2,0)])
        self.assertEqual(evaluate(rows,['x'],['y'],'floor'),('unidentifiable',None,()))
        with self.assertRaises(ValueError):
            evaluate(rows,['x'],['x'],'within')
