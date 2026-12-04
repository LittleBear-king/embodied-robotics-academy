import unittest
from lifecycle import fixture, replay

class LifecycleTests(unittest.TestCase):
    def test_fixed_cases(self):
        expected = {
            "balanced":[("checked-out",1,0),("published",1,1),("retired",0,0)],
            "hold_only":[("checked-out",1,0),("retired",0,0)],
            "missing_retire":[("checked-out",1,0),("published",1,1)],
            "same_label_new_cycle":[("checked-out",1,0),("retired",0,0),("checked-out",1,0),("no-active-object",1,0),("published",1,1),("retired",0,0)],
            "bad_transitions":[("no-held-object",0,0),("checked-out",1,0),("duplicate-cycle",1,0),("published",1,1),("no-held-object",1,1),("retired",0,0),("no-active-object",0,0)],
            "equal_end_different_history":[("checked-out",1,0),("retired",0,0),("checked-out",1,0),("published",1,1),("retired",0,0)]
        }
        data = fixture()
        self.assertEqual(set(expected),set(data))
        for name, case in data.items():
            with self.subTest(name=name):
                self.assertEqual(replay(case),[(*row,4) for row in expected[name]])

    def test_equal_summary_does_not_fix_history(self):
        data = fixture()
        a,b = [replay(data[name]) for name in ("balanced","equal_end_different_history")]
        self.assertEqual(a[-1], b[-1])
        self.assertNotEqual(a,b)

    def test_retained_is_not_active(self):
        data = fixture()
        a,b = [replay(data[name])[-1] for name in ("balanced","missing_retire")]
        self.assertEqual((a[3],b[3]), (4,4))
        self.assertEqual((a[1],b[1]), (0,1))
