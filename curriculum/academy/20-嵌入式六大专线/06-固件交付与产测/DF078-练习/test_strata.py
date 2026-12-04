from fractions import Fraction as F
from itertools import product
import unittest

from strata import paired

CELLS = tuple(product((0, 1), repeat=3))
EXAMPLE = dict(zip(CELLS, (10, 15, 13, 18, 12, 24, 15, 27)))


class StrataTests(unittest.TestCase):
    def test_only_diagonal(self):
        rows, mean = paired({(0, 0, 0): 10, (1, 1, 1): 27}, 2)
        self.assertEqual(rows, (None, None, None, None))
        self.assertIsNone(mean)

    def test_compare_different_axes(self):
        self.assertEqual(paired(EXAMPLE, 2), ((5, 5, 12, 12), F(17, 2)))
        self.assertEqual(paired(EXAMPLE, 0), ((2, 9, 2, 9), F(11, 2)))
        self.assertEqual(paired(EXAMPLE, 1), ((3, 3, 3, 3), F(3)))

    def test_missing_has_scope(self):
        cells = dict(EXAMPLE)
        del cells[1, 1, 1]
        self.assertEqual(paired(cells, 2), ((5, 5, 12, None), None))
        self.assertEqual(paired(cells, 2, (F(1, 2), F(1, 2), F(0), F(0))),
                         ((5, 5, 12, None), F(5)))

    def test_invalid_input(self):
        for cells, axis, weights in [
            ({(0, 0, True): 2}, 2, (F(1, 4),)*4),
            ({(0, 0, 0): True}, 2, (F(1, 4),)*4),
            (EXAMPLE, True, (F(1, 4),)*4),
            (EXAMPLE, 3, (F(1, 4),)*4),
            (EXAMPLE, 2, (F(0),)*4),
            (EXAMPLE, 2, (F(2), F(-1), F(0), F(0))),
        ]:
            with self.subTest(axis=axis, weights=weights), self.assertRaises(ValueError):
                paired(cells, axis, weights)

    def test_independent_contrast(self):
        checks = 0
        for values in product((-1, 0, 1), repeat=8):
            v0, v1, v2, v3, v4, v5, v6, v7 = values
            expected = (
                F(v4+v5+v6+v7-v0-v1-v2-v3, 4),
                F(v2+v3+v6+v7-v0-v1-v4-v5, 4),
                F(v1+v3+v5+v7-v0-v2-v4-v6, 4),
            )
            cells = dict(zip(CELLS, values))
            for axis, answer in enumerate(expected):
                self.assertEqual(paired(cells, axis)[1], answer)
                checks += 1
        self.assertEqual(checks, 19683)


if __name__ == "__main__":
    unittest.main(verbosity=2)
