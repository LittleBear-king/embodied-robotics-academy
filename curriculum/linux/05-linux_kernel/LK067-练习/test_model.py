import json
import unittest
from collections import Counter
from copy import deepcopy
from itertools import combinations
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [([[0, 0]], []), ([], [[0, 1]]), ([], []), ([[1, 1]], []),
                    ([], [[0, 0]]), ([[1, 1]], [[0, 1]]), ([[1, 1]], [])]
        for card, wanted in zip(CARDS, expected, strict=True):
            result = assess(card)
            self.assertEqual((result["accepted"], result["discarded"]), wanted)

    def test_independent_interval_reference(self):
        counts = Counter()
        for positions in combinations(range(8), 4):
            writes = iter(("WB", "WX", "WY", "WE"))
            reads = iter(("RS", "RX", "RY", "RE"))
            steps = [next(writes) if i in positions else next(reads) for i in range(8)]
            ix = steps.index
            out = assess(dict(id="grid", steps=steps))
            if ix("WB") < ix("RS") < ix("WE"):
                self.assertIn("odd_defer", out["outcomes"])
                self.assertEqual((out["accepted"], out["discarded"]), ([], []))
                counts["defer"] += 1
            else:
                pair = [int(ix("WX") < ix("RX")), int(ix("WY") < ix("RY"))]
                nonoverlap = ix("RE") < ix("WB") or ix("WE") < ix("RS")
                self.assertEqual((out["accepted"], out["discarded"]),
                                 ([pair], []) if nonoverlap else ([], [pair]))
                counts["accept" if nonoverlap else "retry"] += 1
        self.assertEqual(sum(counts.values()), 70)
        self.assertEqual(counts, {"accept": 2, "defer": 34, "retry": 34})

    def test_equal_values_are_not_proof(self):
        out = assess(CARDS[4])
        self.assertEqual((out["discarded"], out["accepted"]), ([[0, 0]], []))

    def test_guards_and_unpublished_scratch(self):
        out = assess(CARDS[6])
        for index, value in ((0, "writer_not_ready"), (2, "writer_busy"),
                             (4, "writer_not_ready"), (9, "reader_not_ready")):
            self.assertEqual(out["outcomes"][index], value)
        partial = assess(CARDS[0] | {"steps": ["RS", "RX", "RY"]})
        self.assertEqual(partial["accepted"], [])

    def test_malformed(self):
        for change in ({"steps": ["W"]}, {"steps": None}, {"id": ""}, {"extra": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assess(CARDS[0] | change)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
