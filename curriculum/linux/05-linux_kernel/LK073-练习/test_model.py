import json
import unittest
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [[["c", "b"], ["a"]], [["c", "b", "a"]], [["c", "b", "a"]],
                    [["a"]], [["b"], ["a"]], [["c", "b"], ["a"]], [["a"]]]
        for row, want in zip(CARDS, expected, strict=True):
            got = assess(row)
            self.assertEqual([h["released"] for h in got["history"] if h["released"]], want)
            self.assertEqual(got["stage"], "settled")

    def test_independent_positions(self):
        n = 0
        for steps, close in product(permutations(("group", "get-b", "get-c", "end")),
                                    ("commit", "rollback")):
            t = steps.index
            ordinary = ["b"] + (["c"] if t("get-b") < t("get-c") else [])
            window = [k for k in ordinary if t("group") < t("get-" + k) < t("end")]
            outside_end_retry = (close == "rollback" and "b" in window
                                 and t("get-c") > t("end"))
            remaining = [k for k in ordinary if not (close == "rollback" and k in window)
                         and not (outside_end_retry and k == "c")]
            actual = [close if x == "end" else x for x in steps]
            got = assess(dict(id="grid", events=["get-a", *actual]))
            self.assertEqual(got["history"][t("end") + 1]["released"],
                             list(reversed(window)) if close == "rollback" else [])
            self.assertEqual(got["held"], ["a", *remaining])
            n += 1
        self.assertEqual(n, 48)

    def test_async_user_not_automatically_stopped(self):
        h = assess(CARDS[2])["history"]
        self.assertEqual((h[6]["outcome"], h[6]["released"]), ("work_live", []))
        self.assertEqual(h[8]["released"], ["c", "b", "a"])

    def test_unregistered_note_separate(self):
        h = assess(CARDS[3])["history"]
        self.assertEqual((h[2]["stage"], h[2]["note"]), ("detached", True))
        self.assertEqual(h[3]["outcome"], "not_settled")
        self.assertEqual(h[-1]["stage"], "settled")

    def test_malformed(self):
        for d in ({"events": ["real"]}, {"events": None}, {"events": [False]}, {"id": ""},
                  {"extra": []}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(CARDS[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
