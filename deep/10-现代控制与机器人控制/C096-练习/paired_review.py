"""Synthetic paired method comparison; no I/O other than stdout."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import sys
import unittest


@dataclass(frozen=True)
class Run:
    block: str
    condition: str
    seed: int
    budget: int
    model: str
    metric: str
    score: int | None


BASE = tuple(Run(f"run-{i}", "base", i, 20, "frozen-v2", "loss", val)
             for i, val in enumerate((10, 14, 12, 8, 18)))
NEW = tuple(replace(b, condition="mod", score=v)
            for b, v in zip(BASE, (8, 15, 9, 8, 14)))


def bundle(rows, role):
    output = {}
    for r in rows:
        if r.condition != role or r.block in output:
            raise ValueError("unexpected treatment or duplicate block")
        output[r.block] = r
    return output


def paired(baseline, variant):
    x, y = bundle(baseline, "base"), bundle(variant, "mod")
    if set(x) != set(y):
        raise ValueError("unbalanced blocks")
    diff, omitted = [], []
    for key in sorted(x):
        a, b = x[key], y[key]
        if (a.budget, a.seed, a.model, a.metric) != (b.budget, b.seed, b.model, b.metric):
            raise ValueError("not same comparison contract")
        if a.score is None or b.score is None:
            omitted.append(key)
        else:
            diff.append((key, a.score-b.score))
    return tuple(diff), tuple(omitted)


def summaries(diff):
    values = tuple(x for _, x in diff)
    if not values:
        raise ValueError("no complete pairs")
    nz = [abs(v) for v in values if v]
    extremal = sum(abs(sum(s*d for s, d in zip(signs, nz))) >= abs(sum(values))
                   for signs in product((-1, 1), repeat=len(nz)))
    return (Q(sum(values), len(values)),
            (sum(v > 0 for v in values), sum(v < 0 for v in values), values.count(0)),
            Q(extremal, 2**len(nz)))


class Tests(unittest.TestCase):
    def test_hand_witness_and_exact_tail(self):
        diff, excluded = paired(BASE, reversed(NEW))
        self.assertEqual(tuple(v for _, v in diff), (2, -1, 3, 0, 4))
        self.assertEqual(summaries(diff), (Q(8, 5), (3, 1, 1), Q(1, 4)))
        self.assertEqual(excluded, ())

    def test_frozen_contract(self):
        for bad in (replace(NEW[0], budget=21), replace(NEW[0], seed=15),
                    replace(NEW[0], model="other"), replace(NEW[0], metric="time")):
            with self.assertRaisesRegex(ValueError, "contract"):
                paired(BASE, (bad,)+NEW[1:])

    def test_failed_score_not_imputed_or_silently_dropped(self):
        diff, excluded = paired(BASE, (replace(NEW[0], score=None),)+NEW[1:])
        self.assertEqual(excluded, ("run-0",))
        self.assertEqual(summaries(diff)[0], Q(3, 2))

    def test_duplicate_and_unbalanced_fail(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            paired(BASE, NEW+NEW[:1])
        with self.assertRaisesRegex(ValueError, "unbalanced"):
            paired(BASE, NEW[1:])

    def test_all_ties_and_permutation_symmetry(self):
        tie = tuple((k, 0) for k, _ in paired(BASE, NEW)[0])
        self.assertEqual(summaries(tie), (0, (0, 0, 5), 1))
        diff = tuple((k, -v) for k, v in paired(BASE, NEW)[0])
        self.assertEqual(summaries(diff), (Q(-8, 5), (1, 3, 1), Q(1, 4)))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        diff, excluded = paired(BASE, NEW)
        print("means, signs, conditional two-sided tail:", summaries(diff))
        print("paired signed data and incomplete pair keys:", diff, excluded)
    else:
        unittest.main()
