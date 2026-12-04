import unittest
from lab import *
class Load(unittest.TestCase):
    def test_counts(self):
        a,b=trial("closed",12,3,2),trial("open",12,3,2)
        self.assertEqual((a["offers"],a["completions"],a["unfinished"]),(5,3,2))
        self.assertEqual((b["offers"],b["completions"],b["unfinished"]),(6,3,3))
    def test_feedback(self):
        self.assertLess(trial("closed",12,4,2)["offers"],trial("closed",12,3,2)["offers"])
        self.assertEqual(trial("open",12,4,2)["offers"],trial("open",12,3,2)["offers"])
    def test_direction(self):
        self.assertEqual(trial("open",12,3,2)["completed_delays"],[3,4,5])
        self.assertEqual(trial("closed",12,3,2)["completed_delays"],[3,6,6])
    def test_cut(self):
        self.assertEqual(trial("open",3,3,10)["completions"],0)
    def test_no_queue_when_spaced(self):
        self.assertTrue(all(a==b for a,b,c in trial("open",50,2,4)["jobs"]))
    def test_capacity(self):
        for m in ("open","closed"):
            self.assertLessEqual(trial(m,30,4,2)["completions"],7)
    def test_reject_invalid(self):
        with self.assertRaises(ValueError):trial("closed",12,4,0)
if __name__=="__main__":unittest.main()
