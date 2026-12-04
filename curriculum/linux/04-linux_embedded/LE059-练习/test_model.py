import unittest
from itertools import product
from fractions import Fraction as F
import json
from model import compare,crossover,interval,report,FIXTURE
D=json.loads(FIXTURE.read_text())
A,B=D["a"],D["b"]

class MaintenanceTests(unittest.TestCase):
    def test_standard(self):
        r=report()
        self.assertEqual([r[k]["decision"] for k in ("short","equal","long","ranges","blocked","pending")],
                         ["a","tie","b","overlap","only_b","unknown_gates"])
        self.assertEqual(r["ranges"]["difference"],(-15,15))
        self.assertEqual(r["crossover"],[6,F(16,3)])
    def test_extremes_independent(self):
        for n,v in product(range(13),range(5)):
            def sample(r):
                return [a+n*b+v*c for a,b,c in product(*r)]
            a,b=D["range_a"],D["range_b"]
            ar,br=sample(a),sample(b)
            brute=[x-y for x,y in product(ar,br)]
            actual=compare(A|{"cost":a},B|{"cost":b},n,v)
            self.assertEqual(actual["difference"],(min(brute),max(brute)))
    def test_gate_independent(self):
        options={True:[True]*3,False:[False,None,True],None:[None,True,True]}
        table={(True,True):"a",(True,False):"only_a",(False,True):"only_b",(False,False):"no_candidate"}
        for x,y in product(options,repeat=2):
            self.assertEqual(compare(A|{"gates":options[x]},B|{"gates":options[y]},4,0)["decision"],
                             table.get((x,y),"unknown_gates"))
    def test_product_scope(self):
        self.assertEqual(compare(A,B|{"scope":"product-B"},4,0)["decision"],"incomparable")
    def test_crossover_edges(self):
        self.assertEqual(crossover((1,2,3),(2,2,3),0),"none")
        self.assertEqual(crossover((1,2,3),(1,2,3),0),"all")
        self.assertEqual(crossover((1,2,3),(2,3,3),0),"none")
    def test_invalid(self):
        with self.assertRaises(ValueError):
            interval([12,6,4],-1,3)
        with self.assertRaises(ValueError):
            interval([[9,0],6,4],2,3)
