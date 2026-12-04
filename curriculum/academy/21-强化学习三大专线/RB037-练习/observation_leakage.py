"""Finite, synthetic data-flow counterfactuals; no robot, model, or training."""
from collections import defaultdict
from itertools import product
import json
import sys
import unittest

VERSION = "paper-boundary-v1"


def token(world, split):
    return 40 + (world if split == "aligned" else -world)


def pack(visible_mm, world, split, mode):
    if mode == "direct":
        return visible_mm, world
    if mode == "proxy":
        return visible_mm, token(world, split)
    if mode == "clean":
        return (visible_mm,)
    raise ValueError("unrecognized observation contract")


def actor(packed, mode):
    x = packed[0]
    if mode == "direct":
        return x - packed[1]
    if mode == "proxy":
        return x - (packed[1] - 40)
    if mode == "clean":
        return x
    raise ValueError("unrecognized actor contract")


def score(action_mm, x_mm, world):
    return abs(action_mm + world - x_mm)


def audit(packer, policy, mode, split, inputs, worlds):
    """Keep allowed input constant; measure exposure and decision changes separately."""
    buckets = defaultdict(set)
    for x, h in product(inputs, worlds):
        p = packer(x, h, split, mode)
        buckets[x].add((p, policy(p, mode)))
    exposed = sum(len({p for p, _ in pairs}) > 1 for pairs in buckets.values())
    varying = sum(len({a for _, a in pairs}) > 1 for pairs in buckets.values())
    return exposed, varying


def report():
    xs = (-1, 0, 1)
    worlds = (-1, 1)
    out = {}
    for mode in ("clean", "direct", "proxy"):
        by_split = {}
        for split in ("aligned", "reversed"):
            outcomes = [score(actor(pack(x, h, split, mode), mode), x, h)
                        for x, h in product(xs, worlds)]
            by_split[split] = dict(n=len(outcomes), perfect=outcomes.count(0),
                                   sum_error_mm=sum(outcomes))
        out[mode] = {"comparisons": audit(pack, actor, mode, "aligned", xs, worlds),
                     "scores": by_split}
    return {"version": VERSION, "position_unit": "mm",
            "offset_unit": "mm", "token_unit": "1", "modes": out}


class Checks(unittest.TestCase):
    def test_pack_does_not_vary_in_clean(self):
        self.assertEqual(pack(0, -1, "aligned", "clean"), (0,))
        self.assertEqual(pack(0, 1, "reversed", "clean"), (0,))
        self.assertEqual(audit(pack, actor, "clean", "aligned", (-1, 0, 1), (-1, 1)), (0, 0))
        with self.assertRaises(ValueError):
            pack(0, 1, "aligned", "unknown")

    def test_direct_observation_and_decision_leak(self):
        p = [pack(0, h, "aligned", "direct") for h in (-1, 1)]
        self.assertEqual(p, [(0, -1), (0, 1)])
        self.assertEqual([actor(v, "direct") for v in p], [1, -1])

    def test_proxy_intervention(self):
        self.assertEqual([token(1, split) for split in ("aligned", "reversed")], [41, 39])
        self.assertEqual([actor(pack(0, 1, split, "proxy"), "proxy")
                          for split in ("aligned", "reversed")], [-1, 1])
        self.assertEqual([score(a, 0, 1) for a in (-1, 1)], [0, 2])

    def test_exposed_even_if_ignored(self):
        self.assertEqual(audit(pack, lambda p, mode: p[0], "proxy", "aligned",
                               (-1, 0, 1), (-1, 1)), (3, 0))

    def test_constant_release_cannot_identify_world(self):
        for x, a in product(range(-6, 7), repeat=2):
            errors = [score(a, x, h) for h in (-1, 1)]
            self.assertGreaterEqual(sum(errors), 2)
            self.assertLessEqual(errors.count(0), 1)

    def test_independent_residual_grid(self):
        # Hand-reduced by mode: distance to an offset, zero, or doubled offset.
        for x, h, split, mode in product(range(-8, 9), (-1, 1),
                                         ("aligned", "reversed"), ("clean", "direct", "proxy")):
            v = pack(x, h, split, mode)
            e = score(actor(v, mode), x, h)
            expected = {"clean": 1, "direct": 0, "proxy": int(split == "reversed")*2}
            self.assertEqual(e, expected[mode])
        r = report()["modes"]
        self.assertEqual(r["proxy"]["scores"]["aligned"]["perfect"], 6)
        self.assertEqual(r["proxy"]["scores"]["reversed"]["sum_error_mm"], 12)
        self.assertEqual(r["direct"]["comparisons"], (3, 3))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main(verbosity=2)
