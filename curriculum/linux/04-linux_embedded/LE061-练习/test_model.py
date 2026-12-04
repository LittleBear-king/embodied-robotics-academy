import json
from itertools import product
import unittest
from model import FIXTURE,inspect,possibilities,report
DATA=json.loads(FIXTURE.read_text())

class EvidenceTests(unittest.TestCase):
    def test_baselines(self):
        r=report()
        self.assertEqual(r["logical"]["logical_range"],[2,4])
        self.assertIsNone(r["logical"]["physical_block"])
        self.assertEqual(r["physical"]["physical_block"],1)
        self.assertIsNone(r["physical"]["marked_bad"])
        self.assertEqual(r["physical"]["ecc"],"uncorrectable")
    def test_mutants(self):
        r=report()
        self.assertTrue(r["marked"]["marked_bad"])
        self.assertEqual(r["stale"]["status"],"reject")
        self.assertEqual(r["invented"]["status"],"reject")
        self.assertEqual(r["unbound"]["status"],"unknown")
    def test_independent_geometry(self):
        sets=({0,1,2,3},{4,5,6,7},{8,9,10,11},{12,13,14,15})
        for i,pages in enumerate(sets):
            for page in pages:
                self.assertEqual(inspect(DATA["physical"]|{"page":page})["physical_block"],i)
        self.assertEqual(inspect(DATA["physical"]|{"page":-1})["status"],"reject")
    def test_independent_marker_oracle(self):
        for state,b,e,bit in product(("uncorrectable","corrected","ok"),(1,2),("r1","old"),(True,False,None)):
            expected={(1,"r1")}.issuperset({(b,e)})
            result=inspect(DATA["physical"]|dict(ecc=state,marker=dict(block=b,era=e,marked=bit)))
            self.assertEqual((result["status"],result["marked_bad"]),
                             ("observed",bit) if expected else ("reject",None))
    def test_projection_counterexample(self):
        worlds=[dict(physical=b,reason=reason,host=[2,4,result])
            for b,reason,result in product(range(3),("media","interface"),("failed","ok"))]
        for result in ("failed","ok"):
            self.assertEqual(possibilities(worlds,[2,4,result]),dict(block_count=3,reason_count=2))
        self.assertEqual(report()["identifiability"],dict(block_count=2,reason_count=2))
    def test_durability_is_never_inferred(self):
        for k in ("logical","physical","stale","marked"):
            self.assertEqual(report()[k]["durability"],"not_tested")
