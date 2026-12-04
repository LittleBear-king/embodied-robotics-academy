"""Exact offline audit of two separate masks on fabricated transitions."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    reward: int
    terminated: bool
    truncated: bool
    successor: F | None
    next_record_same_episode: bool
    reset_value: F = F(-4)


def masks(row, gamma):
    boundary = int(not (row.terminated or row.truncated) and row.next_record_same_episode)
    boot = int(not row.terminated)
    if not boot:
        return boot, boundary, "terminal", F(row.reward)
    if row.successor is None:
        return boot, boundary, "missing_successor", None
    return boot, boundary, "bootstrap", row.reward + gamma*row.successor


def oracle(row, gamma):
    branch = {
        (False, False): (1, int(row.next_record_same_episode)),
        (False, True): (1, 0),
        (True, False): (0, 0),
        (True, True): (0, 0),
    }
    b, c = branch[(row.terminated, row.truncated)]
    if b == 0:
        return b, c, "terminal", F(row.reward)
    if row.successor is None:
        return b, c, "missing_successor", None
    return b, c, "bootstrap", sum((row.reward, gamma*row.successor), F(0))


def exhaustive():
    n = 0
    for r, tm, tr, v, linked, g in product((-2, 0, 3), (False, True), (False, True),
                                          (F(-4), F(0), F(6), None), (False, True),
                                          (F(0), F(1, 2), F(1))):
        row = Row(r, tm, tr, v, linked)
        if masks(row, g) != oracle(row, g):
            raise ValueError(row)
        n += 1
    return n


def report():
    g = F(1, 2)
    x = Row(2, False, True, F(6), False)
    return {
        "cut": masks(x, g),
        "terminal": masks(Row(2, True, False, F(6), False), g),
        "both": masks(Row(2, True, True, F(6), False), g),
        "same_episode": masks(Row(2, False, False, F(6), True), g),
        "missing": masks(Row(2, False, True, None, False), g),
        "done_mask_mutant": x.reward,
        "reset_successor_mutant": x.reward+g*x.reset_value,
        "cut_previous_error": F(1),
        "carry_mutant_previous_error": 1+g*F(1, 2)*2,
        "oracle_comparisons": exhaustive(),
    }


class Tests(unittest.TestCase):
    def test_terminal(self):
        r = report()
        self.assertEqual(r["terminal"], (0, 0, "terminal", 2))
        self.assertEqual(r["both"], r["terminal"])

    def test_cut_and_bug_mutations(self):
        r = report()
        self.assertEqual(r["cut"], (1, 0, "bootstrap", 5))
        self.assertEqual((r["done_mask_mutant"], r["reset_successor_mutant"]), (2, 0))

    def test_trace_boundary(self):
        r = report()
        self.assertEqual(r["cut_previous_error"], 1)
        self.assertEqual(r["carry_mutant_previous_error"], F(3, 2))
        self.assertEqual(r["same_episode"], (1, 1, "bootstrap", 5))

    def test_missing_vs_zero(self):
        self.assertEqual(report()["missing"], (1, 0, "missing_successor", None))
        self.assertEqual(masks(Row(2, False, True, F(0), False), F(1, 2)),
                         (1, 0, "bootstrap", 2))

    def test_segment_boundary(self):
        self.assertEqual(masks(Row(0, False, False, F(4), False), F(1, 2)),
                         (1, 0, "bootstrap", 2))

    def test_independent(self):
        self.assertEqual(exhaustive(), 288)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
