import unittest
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from paper_evidence import Record, Review, grade

CTX = Review()


def row(value, **kw):
    return replace(Record("a", "card-a", 3, "closing", 10, True, value), **kw)


def permitted_decision_ticks(r):
    # Forward enumeration: list every tick at which this record may be used.
    if r is None or r.full is not True or type(r.at) is not int:
        return set()
    if (r.attempt, r.target, r.era, r.phase) != ("a", "card-a", 3, "closing"):
        return set()
    return set(range(r.at, r.at+3))


class PaperReview(unittest.TestCase):
    def test_identical_proxies_different_presence(self):
        i, g = row((15, 10)), row((5, 2))
        for x in (True, False, None):
            evidence = None if x is None else row(x)
            self.assertEqual(grade(CTX, i, g, evidence), (True, True, x))
        self.assertEqual(grade(CTX, row((12, 10)), row((3, 2)), row(True)),
                         (False, False, True))

    def test_independent_window_and_identity(self):
        variations = ({}, {"at": 8}, {"at": 7}, {"at": 11}, {"era": 2},
                      {"attempt": "b"}, {"target": "card-b"}, {"phase": "opening"},
                      {"full": False}, None)
        for i, g, e in product(variations, repeat=3):
            rs = tuple(None if kw is None else row(v, **kw)
                       for kw, v in zip((i, g, e), ((15, 10), (5, 2), False)))
            ideal = tuple(verdict if 10 in permitted_decision_ticks(r) else None
                          for verdict, r in zip((True, True, False), rs))
            self.assertEqual(grade(CTX, *rs), ideal)

    def test_positive_boundaries_and_invalid_value(self):
        self.assertEqual(grade(CTX, row((13, 10)), row((3, 2)), row(1)),
                         (False, False, None))
        self.assertEqual(grade(CTX, row((F(131, 10), 10)),
                               row((F(31, 10), 2)), row(False, at=8)),
                         (True, True, False))
        self.assertEqual(grade(CTX, row((True, 0)), row((-1, 0)), row("present")),
                         (None, None, None))
        self.assertEqual(grade(CTX, row((2, 1), at=False), row((3, 0), era=True),
                               row(True, full=1)), (None, None, None))

    def test_context_guard(self):
        for kw in ({"age": -1}, {"era": -1}, {"now": True}, {"now": 1.0}):
            with self.assertRaises(ValueError):
                grade(replace(CTX, **kw), None, None, None)
