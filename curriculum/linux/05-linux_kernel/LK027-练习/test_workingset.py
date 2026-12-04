import unittest
from workingset import fixture, replay

class WorkingSetTest(unittest.TestCase):
    def test_rows(self):
        a,b,c=("A",),("B",),("C",)
        ab,bc,ac,abc=("A","B"),("B","C"),("A","C"),("A","B","C")
        empty=()
        expected={
            "cold_or_return":[("first-seen",a,a),("first-seen",ab,ab),("resident-hit",ab,ab),("reclaimed",b,ab),("sample",b,ab),("after-reclaim",ab,ab)],
            "resident_not_recent":[("first-seen",a,a),("first-seen",ab,ab),("first-seen",abc,bc),("sample",abc,bc)],
            "same_final_other_history":[("first-seen",b,b),("first-seen",ab,ab)],
            "invalid_reclaim":[("not-resident",empty,empty),("first-seen",a,a),("reclaimed",empty,a),("not-resident",empty,a),("after-reclaim",a,a)],
            "reuse_ages_out":[("first-seen",a,a),("reclaimed",empty,a),("first-seen",b,ab),("first-seen",bc,bc),("after-reclaim",abc,ac)],
            "missing_later_touch":[("first-seen",a,a),("reclaimed",empty,a),("sample",empty,a)]
        }
        data=fixture()
        self.assertEqual(set(data),set(expected))
        for name,case in data.items():
            with self.subTest(name=name):
                self.assertEqual(replay(case),expected[name])

    def test_equal_sets_do_not_identify_return(self):
        data=fixture()
        a,b=[replay(data[k])[-1] for k in ("cold_or_return","same_final_other_history")]
        self.assertEqual(a[1:],b[1:])
        self.assertNotEqual(a[0],b[0])
