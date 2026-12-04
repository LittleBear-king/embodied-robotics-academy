from fractions import Fraction as F
from itertools import product
import json
import unittest
from model import FIXTURE, report, solve, threshold

BASE = json.loads(FIXTURE.read_text())["baseline"]

class AdcTests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(report()["base"],("bounded",(500,660),(800,1300)))
    def test_mutants(self):
        self.assertEqual([row[0] for row in report().values()],
                         ["bounded","reject","unknown","endpoint","reject","reject","reject"])
    def test_grid_oracle(self):
        worlds=product(range(1,15), [(1600,1760),(1600,1600)],
                        [(F(1,2),F(3,5)),(F(1,1),F(3,2))],
                        [(-20,20),(490,510),(1700,1800)])
        count=0
        for code,ref,scale,bias in worlds:
            nodes=[]
            for i,r,g,b in product((F(0),F(1,2),F(1)),
                                     (*ref,F(sum(ref),2)),
                                     (*scale,sum(scale)/2),
                                     (*bias,F(sum(bias),2))):
                nodes.append(((code+i)*r/16-b)/g)
                count+=1
            self.assertEqual(solve(BASE | dict(code=code,ref=ref,gain=scale,bias=bias))[2],
                             (min(nodes),max(nodes)))
        self.assertEqual(count,13608)
    def test_threshold_edges(self):
        bounds=report()["base"][2]
        self.assertEqual([threshold(bounds,x) for x in [799,800,801,1300,1301]],
                         ["yes","yes","unknown","unknown","no"])
        self.assertEqual(threshold(None,0),"unknown")
    def test_ratio_shared_reference(self):
        refs=[F(1600),F(1760)]
        inputs=[r/4 for r in refs]
        self.assertNotEqual(*inputs)
        self.assertEqual([int(16*x/r) for x,r in zip(inputs,refs)],[4,4])
    def test_missing_vs_invalid(self):
        self.assertEqual(solve(BASE|dict(ref=None,code=16))[0],"reject")
        self.assertEqual(solve(BASE|dict(ref=None,code=5))[0],"unknown")
        self.assertEqual(solve(BASE|dict(ref=[10,9]))[0],"reject")
