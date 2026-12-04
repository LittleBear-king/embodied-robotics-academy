from unittest import TestCase,main
from replay import *
class Test(TestCase):
    def test_base(self):
        r=audit(load())
        self.assertEqual((r["published"],r["unique_updates"],r["repeated"]),(8,5,3))
        self.assertEqual([x["kind"] for x in r["records"]],["first_seen","repeated_latest","first_seen","repeated_latest","first_seen","repeated_older","first_seen","first_seen"])
        self.assertEqual(r["records"][5]["latest_seq"],3)
    def test_valid_identical_payload(self):
        r=audit([load()[0],load()[2]])
        self.assertEqual(r["unique_updates"],2)
    def test_new_epoch(self):
        d=load();r=audit([d[0],d[6]])
        self.assertEqual(r["unique_updates"],2)
    def test_conflicting_content(self):
        d=load();d[1][5]=9
        with self.assertRaisesRegex(ValueError,"contradictory"): audit(d)
    def test_conflicting_stamp(self):
        d=load();d[1][3]=99
        with self.assertRaisesRegex(ValueError,"contradictory"): audit(d)
    def test_late_first_seen(self):
        d=load();z=d[0].copy();z[4]=200
        r=audit([d[4],z])
        self.assertEqual(r["records"][-1]["kind"],"first_seen")
        self.assertEqual(r["records"][-1]["latest_seq"],3)
    def test_bad_host_order(self):
        with self.assertRaisesRegex(ValueError,"host order"): audit(list(reversed(load())))
    def test_bool(self):
        d=load();d[0][5]=True
        with self.assertRaises(ValueError): audit(d)
if __name__=="__main__": main()
