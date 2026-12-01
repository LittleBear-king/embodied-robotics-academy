"""Offline synthetic fault tree, not a failure-rate model for any machine."""
from fractions import Fraction as Q
from itertools import combinations, product
import sys
import unittest

A, B, C, D = "primary_local", "monitor_local", "shared_clock", "handoff_bypass"
TREE = ("or", D, ("and", ("or", A, C), ("or", B, C)))
KEYS = (A, B, C, D)
P = {A: Q(1, 100), B: Q(1, 50), C: Q(1, 200), D: Q(1, 1000)}


def evaluate(tree, failed):
    if isinstance(tree, str):
        return tree in failed
    gate, *children = tree
    if not children or gate not in ("or", "and"):
        raise ValueError("unknown or empty gate")
    values = [evaluate(child, failed) for child in children]
    return any(values) if gate == "or" else all(values)


def minimal(candidates):
    sets = set(candidates)
    return {s for s in sets if not any(t < s for t in sets)}


def derive(tree):
    if isinstance(tree, str):
        return {frozenset([tree])}
    gate, *children = tree
    if not children or gate not in ("or", "and"):
        raise ValueError("unknown or empty gate")
    groups = [derive(child) for child in children]
    if gate == "or":
        return minimal(set().union(*groups))
    return minimal(frozenset().union(*choice) for choice in product(*groups))


def exhaust(tree):
    triggering = [
        frozenset(s) for n in range(len(KEYS) + 1)
        for s in combinations(KEYS, n) if evaluate(tree, s)
    ]
    return minimal(triggering)


def measure(predicate):
    total = Q(0)
    for state in product((False, True), repeat=len(KEYS)):
        failed = {k for k, flag in zip(KEYS, state) if flag}
        if predicate(failed):
            weight = Q(1)
            for k in KEYS:
                weight *= P[k] if k in failed else 1 - P[k]
            total += weight
    return total


def closed_form():
    return 1 - (1 - P[D]) * (1 - P[C]) * (1 - P[A] * P[B])


def wrong_branch_product():
    p_left = P[A] + P[C] - P[A] * P[C]
    p_right = P[B] + P[C] - P[B] * P[C]
    return 1 - (1 - P[D]) * (1 - p_left * p_right)


class Checks(unittest.TestCase):
    def test_structural_exact(self):
        self.assertEqual(derive(TREE), {frozenset([C]), frozenset([D]), frozenset([A, B])})
        self.assertEqual(derive(TREE), exhaust(TREE))

    def test_single_clock_not_local_fault(self):
        self.assertTrue(evaluate(TREE, {C}))
        for failed in ({A}, {B}, set()):
            self.assertFalse(evaluate(TREE, failed))

    def test_or_overlaps_need_dedup(self):
        cuts = derive(TREE)
        self.assertTrue(evaluate(TREE, {A, B, C}))
        self.assertLess(measure(lambda f: evaluate(TREE, f)),
                        sum(measure(lambda f: s <= f) for s in cuts))

    def test_exact_arithmetic(self):
        self.assertEqual(measure(lambda f: True), 1)
        self.assertEqual(measure(lambda f: evaluate(TREE, f)), closed_form())
        self.assertLess(wrong_branch_product(), closed_form())

    def test_clock_claim_changes_tree(self):
        # Structurally independent monitor board is not proof. This is a contrast model only.
        altered = ("or", D, ("and", ("or", A, C), B))
        self.assertFalse(evaluate(altered, {C}))
        self.assertIn(frozenset([B, C]), derive(altered))

    def test_validation(self):
        for invalid in (("xor", A, B), ("and",), ("or",)):
            with self.assertRaises(ValueError):
                derive(invalid)
            with self.assertRaises(ValueError):
                evaluate(invalid, set())


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        for cut in sorted(tuple(sorted(part)) for part in derive(TREE)):
            print("cut:", " + ".join(cut))
        print("synthetic probability:", closed_form(), f"{float(closed_form()):.8f}")
        print("wrong independent-branch estimate:", f"{float(wrong_branch_product()):.8f}")
    else:
        sys.exit("use --test or no argument")
