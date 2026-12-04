from unittest import TestCase, main
from sync import *
class T(TestCase):
    def test_baseline(self):
        self.assertEqual(report(load()),dict(same_host_stamp=True,exposure_gap_ms=[1,1],
            timing_status="outside",raw_disparity=1,naive_depth="20",certified_by_this_gate=False))
    def test_sync_manual(self):
        d=load(); d["streams"]["B"].update(offset_ms=-5,u=0)
        r=report(d)
        self.assertEqual((r['naive_depth'],r['timing_status'],r['certified_by_this_gate']),('4','within',True))
    def test_unknown(self):
        d=load(); d["streams"]["B"]["offset_ms"]=None
        self.assertEqual(report(d)["timing_status"],"unknown_clock")
    def test_interval(self):
        d=load();d["streams"]["B"]["exposure_ms"]=[14,15]
        self.assertEqual(report(d)["timing_status"],"uncertain")
    def test_wrong_identity(self):
        d=load();d["streams"]["B"]["frame"]="other"
        with self.assertRaises(ValueError):report(d)
    def test_zero_disparity(self):
        d=load(); d["streams"]["B"]["u"]=5
        self.assertIsNone(report(d)["naive_depth"])
    def test_host_not_model(self):
        d=load();d["streams"]["B"]["host_ms"]=102
        x=report(d);self.assertFalse(x["same_host_stamp"]);self.assertEqual(x["timing_status"],"outside")
if __name__=="__main__":main()
