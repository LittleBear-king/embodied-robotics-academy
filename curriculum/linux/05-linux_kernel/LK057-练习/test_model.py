import copy
import json
import unittest
from itertools import product
from pathlib import Path

from model import schedule


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def slots(rows, policy):
    occupied = [set(), set()]
    result = {}
    for r in rows:
        options = [0] if policy == "global" else (
            [int(r["domain"] == "eye")] if policy == "domain" else [0, 1])
        found = False
        for tick in range(r["arrival"], 1 + sum(item["cost"] + item["arrival"] for item in rows)):
            for i in options:
                trial = set(range(tick, tick + r["cost"]))
                if trial & occupied[i]:
                    continue
                occupied[i].update(trial)
                result[r["id"]] = (tick, tick + r["cost"])
                found = True
                break
            if found:
                break
        if not found:
            raise RuntimeError("reference window")
    return result


class Cases(unittest.TestCase):
    def test_canonical(self):
        expect = {"global": (5, 6, 7, 8), "domain": (5, 2, 6, 4), "pool": (5, 2, 3, 4)}
        for policy, endpoints in expect.items():
            report = schedule(CARDS, policy)
            self.assertEqual(tuple(r["end"] for r in report.values()), endpoints)
            self.assertEqual(sum(r["late"] for r in report.values()), 2 if policy == "global" else 0)

    def test_order_contract_not_deadline(self):
        out = schedule(CARDS, "pool")
        self.assertLess(out["new_face"]["end"], out["old_face"]["end"])
        out = schedule(CARDS, "domain")
        self.assertGreater(out["new_face"]["start"], out["old_face"]["start"])
        self.assertEqual(out["new_face"]["start"], out["old_face"]["end"])

    def test_finite_reference(self):
        checks = 0
        for gaps in product(range(2), repeat=3):
            arrivals = [sum(gaps[:i + 1]) for i in range(3)]
            for costs, domains in product(product(range(1, 4), repeat=3),
                                          product(("face", "eye"), repeat=3)):
                rows = [dict(id=str(i), domain=d, arrival=a, cost=c, deadline=a + 2)
                        for i, (a, c, d) in enumerate(zip(arrivals, costs, domains, strict=True))]
                for policy in ("global", "domain", "pool"):
                    got = schedule(rows, policy)
                    self.assertEqual({k: (r["start"], r["end"]) for k, r in got.items()},
                                     slots(rows, policy))
                    checks += 1
        self.assertEqual(checks, 5184)

    def test_malformed_rejected(self):
        for delta in ({"domain": "other"}, {"arrival": -1}, {"cost": 0},
                      {"deadline": False}, {"extra": 1}, {"id": ""}):
            with self.assertRaises(ValueError):
                schedule([CARDS[0] | delta], "pool")
        with self.assertRaises(ValueError):
            schedule(CARDS, "unknown")
        with self.assertRaises(ValueError):
            schedule(CARDS[::-1], "global")

    def test_duplicate_and_no_mutation(self):
        rows = copy.deepcopy(CARDS)
        with self.assertRaises(ValueError):
            schedule(rows + [rows[0] | {"arrival": 4, "deadline": 8}], "global")
        schedule(rows, "pool")
        self.assertEqual(rows, CARDS)

    def test_tie_preserves_declared_order(self):
        rows = [CARDS[0], CARDS[2] | {"arrival": 0}]
        self.assertEqual(schedule(rows, "domain")["old_face"]["start"], 0)
        self.assertEqual(schedule(rows[::-1], "domain")["new_face"]["start"], 0)


if __name__ == "__main__":
    unittest.main()
