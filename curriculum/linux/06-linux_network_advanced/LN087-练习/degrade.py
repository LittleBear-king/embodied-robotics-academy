"""LN087: deterministic in-memory paper allocation; no network or files."""
from collections import Counter
from itertools import product
from fractions import Fraction
import json
import sys
import unittest


def ordered(a, b, mode):
    if mode == "block":
        return [("A", i) for i in range(a)] + [("B", i) for i in range(b)]
    if mode == "cyclic":
        return [(p, i) for i in range(max(a, b)) for p, n in (("A", a), ("B", b)) if i < n]
    raise ValueError(mode)


def allocate(a, b, cap, tier, order):
    if type(cap) is not int or cap < 0 or any(type(n) is not int or n < 0 for n in (a, b)):
        raise ValueError("nonnegative integer counts and capacity required")
    if tier not in ("full_only", "base_first"):
        raise ValueError(tier)
    ids = ordered(a, b, order)
    remain = cap
    choices = {}
    if tier == "full_only":
        for key in ids:
            cost = 3 if remain >= 3 else 0
            choices[key] = cost
            remain -= cost
    else:
        for key in ids:
            cost = 1 if remain >= 1 else 0
            choices[key] = cost
            remain -= cost
        for key in ids:
            if not choices[key] or remain < 2:
                break
            choices[key] = 3
            remain -= 2
    rows = []
    t = 0
    for key in ids:
        c = choices[key]
        row = {"group": key[0], "index": key[1], "level": {0:"dropped", 1:"base", 3:"full"}[c],
               "start": t if c else None, "finish": t + c if c else None, "cost": c}
        rows.append(row)
        t += c
    return rows


def summarize(rows, cap, deadline):
    report = {}
    for group in ("A", "B", "ALL"):
        subset = [row for row in rows if group == "ALL" or row["group"] == group]
        levels = Counter(row["level"] for row in subset)
        finishes = sorted(row["finish"] for row in subset if row["finish"] is not None)
        successes = sum(t <= deadline for t in finishes)
        n = len(finishes)
        report[group] = {"eligible": len(subset), "full": levels["full"], "base": levels["base"],
                         "dropped": levels["dropped"], "used": sum(row["cost"] for row in subset),
                         "at_deadline": successes,
                         "p95_delivered": finishes[(95*n + 99)//100-1] if n else None,
                         "coverage_at_deadline": str(Fraction(successes,len(subset))) if subset else None}
    report["unused"] = cap - report["ALL"]["used"]
    return report


def oracle_costs(n, cap, tier):
    # Independent enumeration: maximize the policy objectives and prefer earlier tiers
    # on otherwise equal vectors. Used only on tiny fixed grids.
    feasible = (c for c in product((0,3) if tier == "full_only" else (0,1,3), repeat=n)
                if sum(c) <= cap)
    if tier == "full_only":
        key = lambda c: (sum(v == 3 for v in c), c)
    else:
        key = lambda c: (sum(v > 0 for v in c), sum(v == 3 for v in c), c)
    return max(feasible, key=key)


def samples():
    return {name: summarize(allocate(2,2,cap,tier,order),cap,deadline)
            for name, cap, tier, order, deadline in (
                ("full_block",6,"full_only","block",6),
                ("full_cyclic",6,"full_only","cyclic",6),
                ("base_cyclic",6,"base_first","cyclic",6),
                ("base_cyclic_5",6,"base_first","cyclic",5),
                ("base_cyclic_2",2,"base_first","cyclic",2),
                ("full_cyclic_2",2,"full_only","cyclic",2),
            )}


class Checks(unittest.TestCase):
    def test_fixed_cases(self):
        s = samples()
        self.assertEqual(s["full_block"]["B"]["p95_delivered"], None)
        self.assertEqual(s["full_cyclic"]["B"]["p95_delivered"], 6)
        self.assertEqual([s["base_cyclic"][g]["used"] for g in ("A","B")],[4,2])
        self.assertEqual([s["base_cyclic"][g]["p95_delivered"] for g in ("A","B")],[5,6])
        self.assertEqual(s["base_cyclic_5"]["ALL"]["coverage_at_deadline"], "3/4")
        self.assertEqual(s["base_cyclic_2"]["ALL"]["coverage_at_deadline"], "1/2")
        self.assertEqual(s["full_cyclic_2"]["unused"], 2)

    def test_both_allocations_against_oracle(self):
        for a,b,cap,tier,mode in product(range(4),range(4),range(11),
            ("full_only","base_first"),("block","cyclic")):
            rows = allocate(a,b,cap,tier,mode)
            costs = tuple(row["cost"] for row in rows)
            self.assertEqual(costs, oracle_costs(a+b,cap,tier))
            self.assertEqual(len({(row["group"],row["index"]) for row in rows}), a+b)
            cursor = 0
            for row, c in zip(rows,costs):
                if c:
                    self.assertEqual((row["start"],row["finish"]),(cursor,cursor+c))
                else:
                    self.assertEqual((row["start"],row["finish"]),(None,None))
                cursor += c
            self.assertLessEqual(cursor,cap)

    def test_denominators_and_deadline(self):
        for cap,deadline,mode in product(range(11),range(12),("block","cyclic")):
            rows = allocate(2,2,cap,"base_first",mode)
            s = summarize(rows,cap,deadline)
            for g in ("A","B","ALL"):
                d = s[g]
                self.assertEqual(d["full"]+d["base"]+d["dropped"],d["eligible"])
                self.assertLessEqual(d["at_deadline"],d["full"]+d["base"])
            self.assertEqual(s["ALL"]["used"]+s["unused"],cap)

    def test_false_equivalence(self):
        s=samples()
        self.assertEqual(s["full_block"]["ALL"],s["full_cyclic"]["ALL"])
        self.assertNotEqual(s["full_block"]["B"],s["full_cyclic"]["B"])
        self.assertEqual(s["base_cyclic"]["ALL"]["p95_delivered"],s["full_cyclic"]["ALL"]["p95_delivered"])
        self.assertNotEqual(s["base_cyclic"]["ALL"]["coverage_at_deadline"],s["full_cyclic"]["ALL"]["coverage_at_deadline"])

    def test_bad_inputs_and_empty_group(self):
        for args in ((True,2,2,"base_first","cyclic"),(2,2,-1,"base_first","cyclic"),
                     (2,2,2,"unknown","cyclic"),(2,2,2,"base_first","unknown")):
            with self.assertRaises(ValueError):
                allocate(*args)
        report=summarize(allocate(0,1,1,"base_first","cyclic"),1,1)
        self.assertIsNone(report["A"]["coverage_at_deadline"])
        self.assertIsNone(report["A"]["p95_delivered"])


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(samples(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
