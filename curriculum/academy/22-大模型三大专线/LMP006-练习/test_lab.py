import unittest
from lab import *
class Abandonment(unittest.TestCase):
    def test_conservation(self):
        r=report(DATA); self.assertEqual(sum(r["counts"].values()),12)
        self.assertEqual(r["counted"]+r["excluded"],r["original"])
    def test_deleted_bias(self):
        self.assertEqual(report(DATA)["observed_success_over_offered"],"2/3")
        self.assertEqual(report(DATA,True)["observed_success_over_offered"],"4/5")
        self.assertEqual(report(DATA)["success_over_settled"],"8/11")
    def test_same_success_tail(self):
        self.assertEqual(report(DATA)["successful_latency_p90"],report(DATA,True)["successful_latency_p90"])
    def test_pending_bounds(self):
        self.assertEqual(report(DATA)["possible_final_success"],["2/3","3/4"])
    def test_split_server_client(self):
        self.assertEqual(report(DATA)["server_completed_for_abandoned"],1)
    def test_empty(self):
        self.assertIsNone(report([])["observed_success_over_offered"])
        self.assertIsNone(report([])["successful_latency_p90"])
    def test_no_double_attempt(self):
        with self.assertRaises(ValueError):report(DATA+[DATA[0]])
if __name__=="__main__":unittest.main()
