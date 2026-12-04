import unittest
from timeline import cases, review

class TimelineTests(unittest.TestCase):
    def test_cases(self):
        expected = {
            "complete": ("observed", 5, (), ()),
            "gap": ("missing", 4, ((12, 12),), ("early-entry",)),
            "gap_all_seen": ("observed-with-gaps", 5, ((14, 15),), ()),
            "wrong_run": ("missing", 4, ((12, 12),), ("early-entry",)),
            "wrong_clock": ("missing", 4, ((12, 12),), ("early-entry",)),
            "explicit_failure": ("reported-failure:early-entry", 2, (), ()),
            "bad_seq": ("invalid-seq", 0, (), ()),
            "bad_tick": ("invalid-tick", 0, (), ()),
            "transposed": ("stage-order", 5, (), ()),
            "duplicate": ("duplicate-stage", 3, (), ()),
            "initial_unknown": ("missing", 4, (), ("kernel-start",)),
        }
        rows = cases()
        self.assertEqual(set(expected), set(rows))
        for name, wanted in expected.items():
            with self.subTest(name=name):
                status, seen, gaps, missing = review(rows[name])
                self.assertEqual((status,len(seen),gaps,missing),wanted)

    def test_equal_ticks_preserve_sequence(self):
        _, seen, _, _ = review(cases()["complete"])
        self.assertEqual(seen[1:3], (("archive-ready",30),("early-entry",30)))
