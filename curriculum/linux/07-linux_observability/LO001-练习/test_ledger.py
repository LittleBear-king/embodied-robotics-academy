from dataclasses import replace
import unittest
from ledger import Completion, Transfer, account, completion_label, fixture, samples

class TestLedger(unittest.TestCase):
    def test_indistinguishability(self):
        v=fixture();self.assertEqual(v["idle_samples"],v["busy_samples"])
        self.assertEqual(v["busy_total_ms"],6); self.assertEqual(v["busy_samples_shifted"],[1,1])
    def test_half_open(self):self.assertEqual(samples([(2,5)],[1,2,4,5]),[0,1,1,0])
    def test_overlap_counts(self):self.assertEqual(samples([(2,5),(3,4)],[2,3,4]),[1,2,1])
    def test_ledger(self):self.assertEqual(fixture()["record_ledger"]["unresolved"],1)
    def test_invalid_scope(self):
        for n,x,d in [(2,["a","b"],1),(3,["a","a"],0)]:
            with self.assertRaises(ValueError):account(n,x,d)
    def test_usb_layer(self):
        s=fixture()["usb_scope"]
        self.assertEqual({k:v["host_completion"] for k,v in s.items()},
            dict(complete="full",failed="failed_status",short="short",missing="unknown_no_matched_completion",
                 prior_boot="unknown_no_matched_completion",duplicate_id="unknown_ambiguous_completion"))
        self.assertEqual({v["wire"] for v in s.values()},{"unknown"})
    def test_invalid_length(self):
        s=Transfer("b","o",9,12,8); c=Completion("b","o",9,13,0,9)
        self.assertEqual(completion_label(s,[c]),"unknown_invalid_length")
    def test_clock_order(self):
        s=Transfer("b","o",9,12,8); c=Completion("b","o",9,12,0,8)
        self.assertEqual(completion_label(s,[c]),"unknown_no_matched_completion")
if __name__=="__main__":unittest.main()
