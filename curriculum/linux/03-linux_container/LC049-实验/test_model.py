import itertools
import unittest
from model import load_cases, replay


class Cases(unittest.TestCase):
    def test_independent_expectations(self):
        for case in load_cases():
            with self.subTest(case=case["name"]):
                r = replay(case)
                self.assertEqual(
                    [r["states"][-1], *[r[k] for k in (
                        "application_rc", "close_rc", "first", "warnings", "open",
                        "ever_ran", "accepted", "stop_confirmed", "visited")]],
                    case["expected"])
                self.assertEqual(r["shared"], ["catalog"])
                if case["name"] == "stale-receipt":
                    self.assertEqual(r["receipts"], [["view", 7, False]])
                elif case["name"] == "core-blocked":
                    self.assertEqual(r["receipts"], [["view", 8, True]])
                elif case["name"] == "stop-unknown":
                    self.assertEqual(r["receipts"], [])
                else:
                    self.assertEqual(r["receipts"], [["view", 8, True], ["ticket", 8, True]])

    def test_grid_against_prefix_reference(self):
        critical = ["r1", "r2", "c1", "s1", "s2", "a1", "a2"]
        for bits in itertools.product((0, 1), repeat=9):
            failed = dict(zip(critical + ["z1", "z2"], bits))
            given = {key: 11 for key in failed if failed[key]}
            r = replay({"generation": 14, "failures": given})
            ends = [i for i, h in enumerate(critical) if h in given]
            length = min(ends) + 1 if ends else 7
            self.assertEqual(r["visited"], critical[:length]+["z1", "z2"])
            self.assertEqual(r["ever_ran"], length >= 6)
            self.assertEqual(r["accepted"], not ends)
            self.assertEqual(r["application_rc"], 30 if ends else 0)
            self.assertEqual(r["close_rc"], 0)
            self.assertEqual(r["warnings"], [[k,11] for k in ("z1","z2") if k in given])

    def test_invalid_input(self):
        for bad in ({"generation": True}, {"generation": 1, "failures": {"other": 7}},
                    {"generation": 1, "failures": {"r1": True}},
                    {"generation": 1, "failures": {"r1": 0}},
                    {"generation": 1, "recovery": "unknown"}):
            with self.assertRaises(ValueError):
                replay(bad)


if __name__ == "__main__":
    unittest.main()
