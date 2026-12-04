from itertools import permutations
import unittest
from model import load, replay, samples


class Replay(unittest.TestCase):
    def test_fixed(self):
        for c, rows in samples():
            with self.subTest(case=c["name"]):
                out = replay(8, c["count"], rows)
                got = [out["status"], out["reason"]]
                if "history" in out:
                    got += [out["history"][-1], out["pending"], len(out["receipts"]),
                            next((rc for _, k, rc in out["codes"] if k.startswith("start")), None)]
                    self.assertEqual(out["retained"], ["shared-catalog"])
                self.assertEqual(got, c["expected"])

    def test_transport_orders(self):
        for name in ("normal", "failed"):
            rows = load()[name]
            expected = [["new","created","running","stopping","stopped","view-cleared","ticket-cleared","closed"],
                        ["new","created","start-failed","view-cleared","ticket-cleared","closed"]][name == "failed"]
            for order in permutations(rows):
                out = replay(8, len(rows), order)
                self.assertEqual(out["history"], expected)
                self.assertEqual(out["status"], "VERIFIED")

    def test_every_single_gap(self):
        for name in ("normal", "failed"):
            rows = load()[name]
            for i in range(len(rows)):
                out = replay(8, len(rows), rows[:i]+rows[i+1:])
                self.assertEqual((out["status"],out["reason"],len(out["history"])),
                                 ("UNKNOWN","gap",i+1))


if __name__ == "__main__":
    unittest.main()
