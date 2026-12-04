from unittest import TestCase,main
from pathlib import Path
from telemetry import decode
HERE=Path(__file__).resolve().parent
A=(HERE/"sample-v1.jsonl").read_text()
B=(HERE/"sample-v2.jsonl").read_text()
class T(TestCase):
    def test_v1(self): self.assertEqual([r["quality"] for r in decode(A)[1]],["unclassified_v1"]*2)
    def test_v2(self): self.assertEqual([(r["temp_c"],r["quality"]) for r in decode(B)[1]],[(0,"observed"),(None,"missing")])
    def test_unknown(self):
        with self.assertRaisesRegex(ValueError,"line 1"): decode(A.replace('"version":1','"version":3'))
    def test_wrong_unit(self):
        with self.assertRaisesRegex(ValueError,"line 1"): decode(A.replace('"mm"','"m"'))
    def test_wrong_quality(self):
        with self.assertRaisesRegex(ValueError,"line 3"): decode(B.replace('"missing"','"observed"'))
    def test_duplicate_event(self):
        with self.assertRaisesRegex(ValueError,"line 3"): decode(A.replace('"e1"','"e0"'))
    def test_duplicate_member(self):
        with self.assertRaisesRegex(ValueError,"line 2"): decode(A.replace('"x_mm":550','"x_mm":550,"x_mm":551'))
    def test_nonfinite(self):
        for q in ("NaN","1e999","true"):
            with self.assertRaisesRegex(ValueError,"line 2"): decode(A.replace('"temp_c":0','"temp_c":'+q))
    def test_extra(self):
        with self.assertRaisesRegex(ValueError,"line 2"): decode(A.replace('"temp_c":0','"temp_c":0,"extra":1'))
    def test_header_only(self): self.assertEqual(decode(A.splitlines()[0]),(1,[]))
if __name__=="__main__": main()
