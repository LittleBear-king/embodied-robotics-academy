from itertools import product
from unittest import TestCase

from bounds import Span, relation, pair, wait_window


class PaperBounds(TestCase):
    def test_independent_grid(self):
        spans = [(a, b) for a in range(6) for b in range(a, 6)]
        for (a, b), (c, d) in product(spans, repeat=2):
            evidence = {x <= y for x, y in product(range(a, b + 1),
                                                  range(c, d + 1))}
            expected = {frozenset((True,)): "covered",
                        frozenset((False,)): "exceeds",
                        frozenset((False, True)): "undetermined"}
            self.assertEqual(relation(Span(a, b), Span(c, d)),
                             expected[frozenset(evidence)])

    def test_document_pairing(self):
        need, allowance = Span(7, 10), Span(10, 12)
        key = ("phase-P", "rise-window", "u", "rev-B")
        self.assertEqual(pair(key, need, key, allowance), "covered")
        for i in range(len(key)):
            altered = (*key[:i], "other", *key[i+1:])
            self.assertEqual(pair(key, need, altered, allowance), "unpaired")
        self.assertEqual(pair(key, None, key, allowance), "unpaired")
        self.assertEqual(pair(key, need, key, None), "unpaired")
        self.assertEqual(pair(("", *key[1:]), need, ("", *key[1:]),
                              allowance), "unpaired")

    def test_one_timeline(self):
        self.assertEqual(wait_window(Span(20, 22), Span(29, 32)),
                         Span(7, 12))
        self.assertEqual(wait_window(Span(4, 8), Span(6, 11)),
                         Span(0, 7))
        self.assertIsNone(wait_window(Span(9, 10), Span(5, 8)))
        self.assertIsNone(wait_window(Span(0, 1), None))

    def test_reject_bad_units_in_cells(self):
        for lo, hi in [(5, 4), (-1, 2), (True, 1), (0, 1.0)]:
            with self.assertRaises(ValueError):
                Span(lo, hi)
