import json
import unittest
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def allows(order, dependencies, memory=(), cuts=()):
    allowed = []
    for position in permutations(order):
        at = position.index
        if any(at(a) >= at(b) for a, b in dependencies):
            continue
        if any(at(a) >= at(b) for i in cuts for a in order[:i] for b in order[i:]
               if a in memory and b in memory):
            continue
        allowed.append(position)
    return allowed


def relation(rows, pair):
    a, b = pair
    points = {r.index(a) < r.index(b) for r in rows}
    return "open" if len(points) == 2 else "before" if True in points else "reversed"


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [("open", "open"), ("before", "open"), ("before", "before"),
                    ("open", "open"), ("open", "open"), ("before", "open"),
                    ("before", "reversed")]
        for row, pair in zip(CARDS, expected, strict=True):
            got = assess(row)
            self.assertEqual((got["compiler"], got["observer"]), pair)
            self.assertEqual(got["both_before"], pair == ("before", "before"))

    def test_independent_order_enumeration(self):
        links = (("P", "C"), ("C", "F"), ("F", "P"), ("F", "A"))
        count = 0
        for bits, cut, mirror, pair in product(product((0, 1), repeat=4),
                                                ([], [1], [2], [1, 3]),
                                                ([], [["P", "A"], ["A", "F"]]),
                                                (["P", "F"], ["C", "F"])):
            row = CARDS[0] | dict(deps=[list(e) for b, e in zip(bits, links) if b],
                                  cuts=cut, observer=mirror, pair=pair)
            co = allows(row["order"], row["deps"], row["memory"], cut)
            ob = allows(row["order"], mirror)
            if not co or not ob:
                with self.assertRaises(ValueError):
                    assess(row)
            else:
                got = assess(row)
                self.assertEqual((got["compiler"], got["observer"]),
                                 (relation(co, pair), relation(ob, pair)))
            count += 1
        self.assertEqual(count, 256)

    def test_observer_cycle_is_separate(self):
        with self.assertRaises(ValueError):
            assess(CARDS[1] | {"observer": [["P", "F"], ["F", "P"]]})

    def test_missing_boundary_not_inserted(self):
        self.assertEqual(assess(CARDS[1])["observer"], assess(CARDS[0])["observer"])
        self.assertNotEqual(assess(CARDS[1])["compiler"], assess(CARDS[0])["compiler"])

    def test_malformed(self):
        for d in ({"cuts": [True]}, {"cuts": [0]}, {"cuts": [2, 2]}, {"memory": ["X"]},
                  {"deps": [["P", "P"]]}, {"observer": [["P", "Q"]]},
                  {"order": ["P", "P"]}, {"pair": ["P", "X"]}, {"extra": 1}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(CARDS[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
