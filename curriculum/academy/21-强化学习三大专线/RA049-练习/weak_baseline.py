"""Frozen synthetic evidence; no environment, assets, or external data."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
import sys
import unittest


def make_rows(easy, hard):
    return {f"{g}{i}": (g, v) for g, outcomes in (("E", easy), ("H", hard))
            for i, v in enumerate(outcomes)}


BASE = make_rows((1, 1, 1, 1, 1, 0, 0, 0), (1, 1))
NEW = make_rows((1,) * 8, (0, 0))
FRAME = {"budget": 1, "denominator": "planned_ids", "groups": ["E", "H"],
         "metric": "binary_episode_success", "baseline": "frozen_table_v1",
         "primary": "group_balanced", "records": BASE}
RAW = json.dumps(FRAME, sort_keys=True, separators=(",", ":")).encode()
DIGEST = "9786c8dda2a5f66cc058b0ffd5b68cc35c597a42f3d82aefa4bdca3f1d977c64"


def validate_contract(raw, digest):
    if sha256(raw).hexdigest() != digest:
        raise ValueError("unregistered contract")
    return json.loads(raw)


def compare(base, new):
    if not base or base.keys() != new.keys():
        raise ValueError("candidate lacks a matching planned result")
    if any(base[k][0] != new[k][0] or type(base[k][1]) is not int or type(new[k][1]) is not int
           or base[k][1] not in (0, 1) or new[k][1] not in (0, 1) for k in base):
        raise ValueError("result contract violated")
    groups = sorted({g for g, y in base.values()})
    delta = {g: F(sum(new[k][1] - v for k, (h, v) in base.items() if h == g),
                  sum(h == g for h, _ in base.values())) for g in groups}
    pooled = F(sum(v for _, v in new.values()) - sum(v for _, v in base.values()), len(base))
    balanced = sum(delta.values()) / len(groups)
    return pooled, balanced, tuple(delta.values())


def reference(base, new):
    outcomes = []
    for data in (base, new):
        ranks = sorted(data.values())
        groups = sorted({g for g, _ in ranks})
        rates = [F(sum(y for h,y in ranks if g == h), sum(g == h for h,_ in ranks))
                 for g in groups]
        outcomes.append((F(sum(y for _,y in ranks), len(ranks)), sum(rates) / len(rates), rates))
    a, b = outcomes
    return b[0]-a[0], b[1]-a[1], tuple(y-x for x,y in zip(a[2], b[2]))


def report():
    validate_contract(RAW, DIGEST)
    pool, balance, group = compare(BASE, NEW)
    return dict(frozen=DIGEST, pooled=str(pool), balanced=str(balance),
                groups=list(map(str, group)), rows=len(BASE), grid=2**10)


class Test(unittest.TestCase):
    def test_locked_reference(self):
        self.assertEqual(validate_contract(RAW, DIGEST)["primary"], "group_balanced")
        with self.assertRaises(ValueError):
            validate_contract(RAW.replace(b"group_balanced", b"pooled"), DIGEST)
        with self.assertRaises(ValueError):
            validate_contract(RAW.replace(b'"budget":1', b'"budget":2'), DIGEST)

    def test_finite_grid(self):
        for a, b in product(product((0, 1), repeat=5), repeat=2):
            left, right = (make_rows(x[:3], x[3:]) for x in (a, b))
            self.assertEqual(compare(left, right), reference(left, right))

    def test_reversal(self):
        self.assertEqual(compare(BASE, NEW), (F(1, 10), F(-5, 16), (F(3, 8), F(-1))))

    def test_missing_not_performance(self):
        dropped = {k: v for k, v in NEW.items() if k != "H1"}
        with self.assertRaises(ValueError):
            compare(BASE, dropped)

    def test_group_identity(self):
        with self.assertRaises(ValueError):
            compare(BASE, NEW | {"E0": ("H", 1)})

    def test_success_contract(self):
        with self.assertRaises(ValueError):
            compare(BASE, NEW | {"E0": ("E", 2)})


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
