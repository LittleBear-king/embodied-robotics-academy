import itertools
import unittest

from topology import EDGES, acyclic, assess


class Review(unittest.TestCase):
    def test_all_orders(self):
        passed = []
        for order in itertools.permutations("PCREH"):
            i = order.index
            expected = i("P") < i("R") < i("E") < i("H") and i("C") < i("E")
            actual = assess("r", (("r", name, tick) for tick, name in enumerate(order)))
            self.assertEqual(actual[0] == "supported", expected)
            if expected:
                passed.append("".join(order))
        self.assertEqual(set(passed), {"CPREH", "PCREH", "PRCEH"})

    def test_coverage(self):
        ordered = tuple(("r", role, tick) for tick, role in enumerate("PCREH"))
        for bits in itertools.product((False, True), repeat=5):
            present = {row[1] for row, bit in zip(ordered, bits) if bit}
            expected = tuple((a, b, "before" if {a, b} <= present else "missing") for a, b in EDGES)
            seen = [row for row, bit in zip(ordered, bits) if bit]
            self.assertEqual(assess("r", seen), ("supported" if all(bits) else "unresolved", expected))

    def test_mixed(self):
        rows = (("r", "C", 1), ("r", "E", 1), ("r", "H", 3), ("old", "P", 0))
        self.assertEqual(assess("r", rows)[0], "contradicted")
        good = tuple(("r", role, tick) for tick, role in enumerate("PCREH"))
        self.assertEqual(assess("r", (*good, good[0]))[0], "supported")
        self.assertEqual(assess("r", (*good, ("r", "R", 8)))[0], "unresolved")

    def test_graph(self):
        self.assertTrue(acyclic("PCREH", EDGES))
        self.assertFalse(acyclic("PCREH", (*EDGES, ("E", "P"))))
        with self.assertRaises(ValueError):
            acyclic("PCREH", (*EDGES, ("E", "X")))


if __name__ == "__main__":
    unittest.main()
