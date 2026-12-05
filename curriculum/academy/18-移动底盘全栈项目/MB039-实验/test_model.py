import unittest,json
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from model import combine

def routes(err):
    # Independent directed-step witness: unit square with first-leg excess,
    # then local side displacement and unwrapped extra quarter turn.
    x=y=F(0); east,north=1,0; heading=0
    for dx,dy,dk in err:
        for j in range(4):
            d=1+F(dx) if j==0 else F(1)
            x,y=x+d*east,y+d*north
            east,north=-north,east
        x,y=x-F(dy)*north,y+F(dy)*east
        for _ in range(dk % 4):
            east,north=-north,east
        heading+=dk
        yield x,y,heading

class Test(unittest.TestCase):
    def test_fixed(self):
        cards=json.loads(Path(__file__).with_name('cases.json').read_text())
        z={key:list(combine(err)) for key,err in cards.items()}
        self.assertEqual(z['constant_translation'],[(1,0,0),(2,0,0),(3,0,0),(4,0,0)])
        self.assertEqual(z['turning_transfer'],[(1,0,1),(1,1,2),(0,1,3),(0,0,4)])
        self.assertEqual(z['alternating_translation'][-1],(0,0,0))
        self.assertEqual(z['opposite_order'][-1],(0,1,1))
        self.assertEqual(z['translation_first'][-1],(1,0,1))
        self.assertEqual(z['heading_without_position'][-1],(0,0,4))
    def test_steps_independent(self):
        bank=list(product((F(-1,2),F(0),F(1,2)),(F(-1,3),F(0),F(1,3)),(-1,0,1,2)))
        for a,b in product(bank,repeat=2):
            self.assertEqual(list(combine((a,b))),list(routes((a,b))))
    def test_one_vs_prefix(self):
        for k in (-3,-1,1,3):
            xs=list(combine([(1,0,k)]*4))
            self.assertEqual(xs[-1],(0,0,4*k))
            self.assertEqual(max(x*x+y*y for x,y,a in xs),2)
        with self.assertRaises(ValueError):
            list(combine([[1,1,0.5]]))
