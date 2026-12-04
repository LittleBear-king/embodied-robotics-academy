import unittest
from lab import *
class SyntheticRedactions(unittest.TestCase):
    def test_dictionary_confusion(self):
        a=audit(CASES,"dictionary"); self.assertEqual((a["tp"],a["fp"],a["fn"]),(8,6,0))
    def test_context_tradeoff(self):
        a=audit(CASES,"context"); self.assertEqual((a["tp"],a["fp"],a["fn"]),(6,2,2))
    def test_same_surface_different_meaning(self):
        self.assertEqual(detect(CASES[2][1],"context"),set())
        self.assertTrue(detect(CASES[0][1],"context"))
    def test_missed_role(self):
        r=audit(CASES,"context"); self.assertEqual([v["id"] for v in r["cases"] if v["fn"]],["f"])
    def test_placeholder(self):
        r=audit(CASES,"context"); self.assertEqual([v["id"] for v in r["cases"] if v["fp"]],["g"])
    def test_no_candidates(self):
        self.assertIsNone(audit([("z","设备",None)],"context")["recall"])
    def test_preserve_positions(self):
        out=audit(CASES,"context")["cases"]
        for r,(_,text,_) in zip(out,CASES): self.assertEqual(len(r["redacted"]),len(text))
if __name__=="__main__":unittest.main()
