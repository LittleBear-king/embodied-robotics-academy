import json
from itertools import product
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from model import HERE,FIXTURE,PIECE,produce,readback,assess,replay,grade

BASE=json.loads(FIXTURE.read_text())
EXPECTED=b'{"format":"classroom","message":"offline","notice":"toy-notice","target":"toy-A","version":"r2"}\n'

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=self.enterContext(TemporaryDirectory(prefix="le060-test-",dir=HERE))
        self.a=Path(self.tmp)/"alpha"
        self.b=Path(self.tmp)/"beta"
        self.a.mkdir()
        self.b.mkdir()
    def pair(self):
        return [produce(self.a,"A",BASE),produce(self.b,"B",BASE)]
    def test_real_synthetic_replay(self):
        rows=self.pair()
        raw=[(root/PIECE).read_bytes() for root in (self.a,self.b)]
        self.assertEqual(raw,[EXPECTED,EXPECTED])
        self.assertEqual(assess(BASE,rows,[readback(self.a,"A"),readback(self.b,"B")]),replay())
    def test_dirty_refused_preserved(self):
        prior=self.a/PIECE
        prior.write_bytes(EXPECTED)
        with self.assertRaises(ValueError):
            produce(self.a,"A",BASE)
        self.assertEqual(prior.read_bytes(),EXPECTED)
    def test_changed_bytes_detected(self):
        rows=self.pair()
        (self.b/PIECE).write_bytes(EXPECTED.replace(b'offline',b'changed'))
        res=assess(BASE,rows,[readback(self.a,"A"),readback(self.b,"B")])
        self.assertEqual(res["status"],"reject")
        self.assertFalse(res["gates"]["read_b"])
    def test_read_missing_and_wrong_source(self):
        rows=self.pair()
        found=readback(self.a,"A")
        self.assertEqual(assess(BASE,rows,[found,None])["status"],"unknown")
        self.assertEqual(assess(BASE,[rows[0]|{"source":"stale"},rows[1]],[found,None])["status"],"reject")
    def test_same_era_is_not_independent(self):
        rows=self.pair()
        rows[1]["era"]="A"
        self.assertFalse(assess(BASE,rows,[readback(self.a,"A"),readback(self.b,"A")])["gates"]["separate"])
    def test_independent_gate_oracle(self):
        eligible=set(product((True,None),repeat=6))
        for state in product((True,False,None),repeat=6):
            self.assertEqual(grade(state),"reject" if state not in eligible else
                             "pass" if state==(True,)*6 else "unknown")
