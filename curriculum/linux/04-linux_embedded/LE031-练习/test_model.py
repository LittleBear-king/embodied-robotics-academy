from collections import Counter
from itertools import combinations, product
from pathlib import Path
import json
import unittest

from model import bundle, coverage, evaluate, horizon, select

PACK = json.loads(Path(__file__).with_name("cases.json").read_text())
ROWS = {row["id"]: {**PACK["common"], **row} for row in PACK["cases"]}
NEED = PACK["requirements"]


class Releases(unittest.TestCase):
    def test_ranking_only_after_gates(self):
        got = select(PACK)
        self.assertEqual(got["qualified"], ["B", "A", "C"])
        by_id = {row["id"]: row for row in got["cards"]}
        self.assertEqual([by_id[k]["margin"] for k in "ABC"], [0, 5, 12])
        self.assertEqual(by_id["developer"]["gates"]["channel"], "reject")

    def test_pin_and_integration_not_conflated(self):
        moved = evaluate(ROWS["moved"], NEED)
        self.assertEqual((moved["decision"], moved["mismatch"]), ("reject", ["note", "commit"]))
        foreign = evaluate(ROWS["foreign-integration"], NEED)
        self.assertEqual((foreign["decision"], foreign["gates"]["integration"]), ("hold", "hold"))
        against = evaluate({**ROWS["A"], "integration": ["src-A", False]}, NEED)
        self.assertEqual(against["gates"]["integration"], "reject")

    def test_short_and_unseen(self):
        short = evaluate(ROWS["short"], NEED)
        self.assertEqual({k for k, v in short["gates"].items() if v == "reject"},
                         {"horizon", "fix", "board"})
        self.assertEqual((short["missing_boards"], short["missing_fixes"]), (["R2"], ["resume-1"]))
        self.assertEqual(evaluate(ROWS["no-rollback"], NEED)["decision"], "hold")
        for repairs, expect in [(None, "hold"), ([], "reject")]:
            self.assertEqual(evaluate({**ROWS["A"], "fixes": repairs}, NEED)["gates"]["fix"], expect)

    def test_bad_card_not_silently_coerced(self):
        for delta in ({"end": True}, {"boards": ["R1", "R1"]}, {"burden": -1}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                evaluate({**ROWS["A"], **delta}, NEED)
        with self.assertRaises(ValueError):
            select({**PACK, "cases": PACK["cases"] * 2})

    def test_independent_matrix(self):
        counts = Counter()
        for scenario in product(("pass", "hold", "reject"), repeat=7):
            rejected = [i for i, x in enumerate(scenario) if x == "reject"]
            absent = [i for i, x in enumerate(scenario) if x == "hold"]
            reference = "reject" if rejected else "hold" if absent else "pass"
            self.assertEqual(bundle(scenario), reference)
            counts[reference] += 1
        self.assertEqual(counts, {"pass": 1, "hold": 127, "reject": 2059})

    def test_independent_deadline_and_board_enumeration(self):
        count = 0
        for end, need in product([None, *range(5)], range(5)):
            expected = "hold" if end is None else (
                "pass" if all(t in list(range(end + 1)) for t in range(need + 1)) else "reject")
            self.assertEqual(horizon(end, need), expected)
            count += 1
        self.assertEqual(count, 30)
        groups = [list(x) for size in range(3) for x in combinations(("R1", "R2"), size)]
        count = 0
        for seen, desired in product([None, *groups], groups):
            missing = None if seen is None else [x for x in desired if x not in seen]
            expect = "hold" if seen is None else "reject" if missing else "pass"
            self.assertEqual(coverage(seen, desired), (expect, missing))
            count += 1
        self.assertEqual(count, 20)


if __name__ == "__main__":
    unittest.main()
