import json
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_cards(self):
        expected = [(15, 17, 0, 5, "late"), (15, 17, 0, 5, "ok"),
                    (25, 28, 2, 15, "late"), (25, 25, 2, 12, "ok"),
                    (None, None, None, 12, "ok"), (15, 18, 0, None, "unresolved")]
        for row, want in zip(CARDS, expected, strict=True):
            got = assess(row)
            self.assertEqual(tuple(got[k] for k in (
                "next_phase", "next_relative", "skipped", "total", "state")), want)

    def test_same_callback_different_attribution(self):
        a, b = map(assess, CARDS[:2])
        self.assertEqual(list(a["gaps"].values()), [0, 2, 2, 1])
        self.assertEqual(list(b["gaps"].values()), [2, 0, 2, 1])

    def test_phase_grid_via_enumeration(self):
        count = 0
        for target, period, delay, post in product(range(4), range(1, 7), range(20), range(4)):
            tick = target + delay
            future = target
            visited = []
            while future <= tick:
                visited.append(future)
                future += period
            row = dict(id="grid", target=target, period=period, eligible=target,
                       callback=tick, worker=tick, finish=tick + post, deadline=tick + 2)
            got = assess(row)
            self.assertEqual(got["next_phase"], future)
            self.assertEqual(got["skipped"], len(visited[1:]))
            self.assertEqual(got["next_relative"] - future, tick - visited[-1])
            self.assertEqual(sum(got["gaps"].values()), got["total"])
            self.assertEqual(got["state"], "late" if post == 3 else "ok")
            count += 1
        self.assertEqual(count, 1920)

    def test_partial_only_unobserved_gaps_null(self):
        out = assess(CARDS[4])
        self.assertEqual(out["gaps"], {"eligible": 2, "callback": None,
                                       "worker": None, "finish": 1})
        self.assertEqual(out["state"], "ok")

    def test_rejects_inconsistent_across_hole(self):
        for delta in ({"target": -1}, {"period": 0}, {"deadline": False}, {"id": ""},
                      {"extra": 2}, {"eligible": 12, "callback": None, "worker": 11}, {"finish": 13}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                assess(CARDS[0] | delta)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
