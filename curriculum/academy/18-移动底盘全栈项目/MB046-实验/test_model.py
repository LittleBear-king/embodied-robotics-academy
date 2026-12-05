from fractions import Fraction as F
from itertools import product
import json,unittest
from pathlib import Path
from model import compare, project, planes, allowed

class Tests(unittest.TestCase):
    def test_fixed(self):
        book=json.loads(Path(__file__).with_name('cases.json').read_text())
        r=[compare(*row[1:]) for row in book]
        self.assertEqual(r[0],((1,1),(F(1,2),F(3,2)),(1,0),True,True))
        self.assertEqual(r[1],((F(1,2),F(3,2)),(F(3,2),F(5,2)),(F(1,2),2),False,False))
        self.assertEqual(r[2][0],(F(3,2),F(1,2)))
        self.assertIsNone(r[3][0])
    def test_support_certificate(self):
        V=planes(((-1,1),(-3,3)),((1,0),(0,1)))
        W=planes(((-2,2),(-2,2)),((1,-1),(1,1)))
        # Given shape directly from upper/lower diamond edges clipped at x=+-1.
        poly=[(-1,-1),(0,-2),(1,-1),(1,1),(0,2),(-1,1)]
        for x,y,wx,wy in product(range(-4,5),range(-4,5),(1,2,3),(1,2,3)):
            z=project((x,y),V+W,(wx,wy))
            self.assertTrue(allowed(z,V+W))
            for a,b in poly:
                self.assertLessEqual(wx*(x-z[0])*(a-z[0])+wy*(y-z[1])*(b-z[1]),0)
    def test_degeneracy(self):
        C=[(1,0,0),(-1,0,0),(0,1,2),(0,-1,2)]
        self.assertEqual(project((10,3),C),(0,2))
        self.assertEqual(project((10,1),C),(0,1))
        with self.assertRaises(ValueError):project((1,1),[],(0,1))
    def test_inside(self):
        C=[(1,0,2),(0,1,2),(-1,0,2),(0,-1,2)]
        self.assertEqual(project((F(1,3),F(-1,3)),C),(F(1,3),F(-1,3)))
