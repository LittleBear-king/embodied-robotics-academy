import json
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

from model import assess, audit


ROWS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed_contests(self):
        a = audit(ROWS)
        values = [("within", 6, 0, 4), ("within", 6, 4, 0),
                  ("context_forbidden", None, None, None),
                  ("context_forbidden", None, None, None),
                  ("cycle", None, None, None), ("recursive_forbidden", None, None, None),
                  ("late", 2, 0, 0), ("within", 1, 0, 0)]
        for row, expected in zip(ROWS, values, strict=True):
            self.assertEqual(tuple(a[row["id"]][key] for key in
                ("state", "elapsed", "busy_wait", "parked_wait")), expected)

    def test_tick_reference_512_cases(self):
        count = 0
        for policy, ctx, wait, steps, budget in product(
                ("park", "spin"), ("task", "atomic"), range(4), range(1, 5), range(8)):
            card = dict(id="grid", policy=policy, context=ctx,
                        owner="independent" if wait else "free", hold=wait,
                        inside=steps, may_sleep=False, budget=budget)
            got = assess(card)
            if policy == "park" and ctx == "atomic":
                self.assertEqual(got["state"], "context_forbidden")
            else:
                ticks = []
                owner = wait
                remaining = steps
                while remaining:
                    if owner:
                        ticks.append(policy)
                        owner -= 1
                    else:
                        ticks.append("inside")
                        remaining -= 1
                self.assertEqual(got["elapsed"], len(ticks))
                self.assertEqual(got["parked_wait"], ticks.count("park"))
                self.assertEqual(got["busy_wait"], ticks.count("spin"))
                self.assertEqual(got["state"], "within" if ticks[:budget] == ticks else "late")
            count += 1
        self.assertEqual(count, 512)

    def test_cycle_not_fixed_by_other_policy(self):
        v = ROWS[4] | {"policy": "park", "context": "task"}
        self.assertEqual(assess(v)["state"], "cycle")
        self.assertEqual(assess(v | {"budget": 1000})["state"], "cycle")

    def test_qualification_precedes_duration(self):
        self.assertEqual(assess(ROWS[2])["state"], "context_forbidden")
        self.assertEqual(assess(ROWS[3] | {"inside": 1})["state"], "context_forbidden")

    def test_bad_inputs(self):
        for d in ({"hold": False}, {"inside": 0}, {"hold": 0}, {"may_sleep": 1},
                  {"id": ""}, {"context": "racing"}, {"extra": 4}, {"budget": -1}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(ROWS[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(ROWS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, ROWS)


if __name__ == "__main__":
    unittest.main()
