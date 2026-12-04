import csv, tempfile, unittest
from pathlib import Path
from lab import FIELDS, DEFAULT, run, row_result

class TestAudit(unittest.TestCase):
    def setUp(self):
        with DEFAULT.open(encoding="utf8") as f: self.base=next(csv.DictReader(f))
    def check(self,**change):
        return row_result({**self.base,**change})
    def test_fixture(self):
        r=run(DEFAULT)
        self.assertEqual([(x["sample"],x["verdict"]) for x in r],
            list(zip("ABCDEF",["inside","outside","overlap","unknown","unknown","unknown"])))
        self.assertEqual(r[1]["bounds_mm"],[815,865])
        self.assertEqual([x.get("reason") for x in r[3:]],["stale","validity","reference"])
    def test_sign(self):
        self.assertEqual(self.check(z_down_mm="-660")["height_mm"],900)
        self.assertEqual(self.check(z_down_mm="-860")["height_mm"],1100)
    def test_touching(self):
        self.assertEqual(self.check(z_down_mm="-630",u_mm="30")["verdict"],"overlap")
        self.assertEqual(self.check(z_down_mm="-630",u_mm="29")["verdict"],"outside")
        self.assertEqual(self.check(z_down_mm="-690",u_mm="30")["verdict"],"inside")
    def test_clock(self):
        self.assertEqual(self.check(receipt_ms="1080")["verdict"],"inside")
        self.assertEqual(self.check(receipt_ms="1081")["reason"],"stale")
        self.assertEqual(self.check(receipt_ms="999")["reason"],"clock")
    def test_invalid(self):
        for fields in [dict(u_mm="-1"),dict(z_down_mm="nan"),dict(receipt_ms="-1")]:
            self.assertEqual(self.check(**fields)["reason"],"format")
    def test_invariance(self):
        shifted={**self.base,"z_down_mm":"240","sample_ms":"1100","receipt_ms":"1120"}
        self.assertEqual(row_result(shifted,ground=1240),self.check())
    def test_schema(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"bad.csv"; p.write_text("bad\n0\n")
            with self.assertRaises(ValueError):run(p)
            p.write_text(DEFAULT.read_text()+DEFAULT.read_text().splitlines()[1]+"\n")
            with self.assertRaises(ValueError):run(p)
    def test_nominal_is_not_sufficient(self):
        self.assertEqual(self.check(z_down_mm="-675",u_mm="30")["verdict"],"overlap")
        self.assertEqual(self.check(z_down_mm="-675",u_mm="0")["verdict"],"inside")
if __name__=="__main__": unittest.main()
