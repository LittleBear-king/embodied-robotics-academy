import unittest
from private_trace import fixture,replay

class PrivateTraceTests(unittest.TestCase):
    def test_declared_replies(self):
        expected = {
            "read_then_private":[("first-read","seed"),("already-visible","seed"),("first-read","seed"),("base-to-private","amber"),("already-visible","amber"),("already-visible","seed")],
            "write_first":[("first-private-write","amber"),("private-write","blue"),("already-visible","blue"),("first-read","seed")],
            "denied_not_materialized":[("denied",None),("first-read","seed")],
            "unmapped_and_foreign":[("unknown-view",None),("unmapped-label",None),("first-read","seed")],
            "missing_observation":[("first-private-write","amber"),("already-visible","amber")],
        }
        cases = fixture()
        self.assertEqual(set(expected),set(cases))
        for name, case in cases.items():
            with self.subTest(name=name):
                self.assertEqual(replay(case),expected[name])

    def test_repeat_does_not_modify_seed_or_views(self):
        case = fixture()["read_then_private"]
        self.assertEqual(replay(case),replay(case))
        self.assertEqual(case["seed"],{"p":"seed"})
