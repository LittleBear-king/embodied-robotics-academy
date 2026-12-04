import unittest
from lab import *
class ColdWarm(unittest.TestCase):
    def test_demo(self):
        s=summarize(DEMO); self.assertEqual((s["first_mean"],s["warm_mean"],s["paired_delta"]),(115,F(55,2),F(175,2)))
    def test_components(self):
        p=summarize(DEMO)["pairs"][0]["first"]
        self.assertEqual(p["ready_wait"]+p["ready_to_first"],p["ttfv"])
    def test_order(self):self.assertEqual(summarize(DEMO),summarize(DEMO[::-1]))
    def test_no_warm(self):self.assertIsNone(summarize(DEMO[:1])["paired_delta"])
    def test_reject_mixed(self):
        with self.assertRaises(ValueError): summarize([DEMO[0],Trial("a","other",(8,9,10,11))])
    def test_invalid(self):
        with self.assertRaises(ValueError): summarize([Trial("a","x",(0,4,3,7))])
    def test_pool_is_not_paired(self):
        s=summarize(DEMO+[Trial("a","short",(500,500,520,560))])
        self.assertNotEqual(s["first_mean"]-s["warm_mean"],s["paired_delta"])
if __name__=="__main__":unittest.main()
