from itertools import product
from unittest import TestCase

from frame import Span, pair


class PaperFrames(TestCase):
    def test_independent_cell_grid(self):
        for marks in product("AC?", repeat=4):
            opened = [Span("Q", i, i+1, m == "A") for i, m in enumerate(marks) if m != "?"]
            wanted = ("split" if "C" in marks else
                      "same" if marks == tuple("AAAA") else "undetermined")
            self.assertEqual(pair("Q", 0, 4, opened), wanted)

    def test_coverage_union_and_interior_gap(self):
        self.assertEqual(pair("Q", 1, 9, [Span("Q", 0, 5, True), Span("Q", 5, 10, True)]), "same")
        self.assertEqual(pair("Q", 1, 9, [Span("Q", 0, 4, True), Span("Q", 5, 10, True)]), "undetermined")
        self.assertEqual(pair("Q", 1, 9, [Span("Q", 0, 4, True), Span("Q", 8, 10, True),
                                            Span("Q", 5, 7, False)]), "split")

    def test_conflict_and_scope(self):
        plus = Span("Q", 0, 5, True)
        self.assertEqual(pair("Q", 0, 5, [plus, Span("Q", 2, 4, False)]), "conflict")
        self.assertEqual(pair("Q", 0, 5, [plus, Span("R", 2, 4, False)]), "same")
        self.assertEqual(pair("Q", 0, 5, [Span("R", 0, 5, True)]), "undetermined")

    def test_half_open_and_validation(self):
        self.assertEqual(pair("Q", 1, 9, [Span("Q", 1, 9, True), Span("Q", 9, 10, False)]), "same")
        with self.assertRaises(ValueError):
            Span("Q", 4, 4, True)
        with self.assertRaises(ValueError):
            pair("Q", 4, 1, [])
