import itertools
import unittest
from model import load, build, check


class MinimizationTests(unittest.TestCase):
    def test_modes(self):
        data = load()
        a, clean = build(data["examples"], "minimal")
        b, wide = build(data["examples"], "full-copy")
        self.assertEqual(a, b)
        self.assertEqual(a, ["accepted", "quantity", "kind", "quantity"])
        self.assertEqual(check(a, clean), [])
        self.assertEqual(check(b, wide), [f"{i}:fields" for i in range(4)])

    def test_non_interference(self):
        values = [(None, "quantity"), (-1, "quantity"), (0, "accepted"), (9, "accepted"),
                  (10, "quantity"), (True, "quantity"), ("7", "quantity"), (7.0, "quantity")]
        for (kind, result_if_bad_kind), (quantity, verdict), memo, identifier in itertools.product(
            [("sample", None), ("other", "kind")], values, ["PAPER-X", "PAPER-Y", None], ["A", "B", None]
        ):
            expected = result_if_bad_kind or verdict
            row = {"kind": kind, "quantity": quantity, "memo": memo, "id": identifier}
            self.assertEqual(build([row], "minimal"), ([expected], [{"result": expected}]))
            self.assertEqual(check(*build([row], "full-copy")), ["0:fields"])

    def test_probe_contract(self):
        for record, expected in [
            ([], ["count"]),
            ([{}], ["0:fields", "0:result"]),
            ([{"result": "kind"}], ["0:result"]),
            ([{"result": "accepted", "unapproved": None}], ["0:fields"]),
            ([{"result": "accepted", "details": {"memo": "PAPER"}}], ["0:fields"]),
        ]:
            self.assertEqual(check(["accepted"], record), expected)
