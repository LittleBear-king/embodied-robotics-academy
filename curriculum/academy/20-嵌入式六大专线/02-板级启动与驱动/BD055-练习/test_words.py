from itertools import product
from unittest import TestCase

from words import View, decode, join_words, inspect


class PaperWords(TestCase):
    def test_independent_meanings(self):
        for width in range(1, 7):
            for wanted, order in product(range(1 << width), ("high", "low")):
                natural = format(wanted, f"0{width}b")
                phrase = natural if order == "high" else natural[::-1]
                self.assertEqual(decode(tuple(map(int, phrase)), width, order),
                                 (wanted,))

    def test_significant_group_order_is_independent(self):
        symbols = (1, 0, 1, 1, 0, 0)
        self.assertEqual(decode(symbols, 3, "high"), (5, 4))
        self.assertEqual(decode(symbols, 3, "low"), (5, 1))
        self.assertEqual(join_words((5, 4), 3, "high"), 44)
        self.assertEqual(join_words((5, 4), 3, "low"), 37)
        self.assertEqual(join_words((5, 1), 3, "high"), 41)

    def test_palindromic_source_is_not_universal_witness(self):
        same = (1, 0, 1)
        self.assertEqual(decode(same, 3, "high"), decode(same, 3, "low"))
        witness = (1, 1, 0)
        self.assertNotEqual(decode(witness, 3, "high"), decode(witness, 3, "low"))
        self.assertEqual(inspect(witness, 3, "high", False, True), View("unproved"))
        self.assertEqual(inspect(witness, 3, "high", True, None), View("unproved"))

    def test_no_padding_no_boolean_coercion(self):
        self.assertEqual(inspect((1, 0), 3, "high", True, True), View("malformed"))
        self.assertEqual(inspect((1, None, 0), 3, "high", True, True), View("malformed"))
        self.assertEqual(inspect((1, 1, 0), 3, "high", True, True), View("decoded", (6,)))
        with self.assertRaises(ValueError):
            decode((True,), 1, "high")
        with self.assertRaises(ValueError):
            join_words((8,), 3, "high")
