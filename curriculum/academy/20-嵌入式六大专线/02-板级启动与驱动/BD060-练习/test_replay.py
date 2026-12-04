from dataclasses import replace
from itertools import product
from unittest import TestCase

from replay import Case, evaluate, checkpoint, resume


class PaperReplay(TestCase):
    def test_independent_table(self):
        for mode, width, start, stop, payload, published in product(
            ("mark", "clear"), (2, 3), range(0, 7), range(1, 8),
            ("old", "new", "mixed"), (False, True)
        ):
            case = Case("Q", mode, width, start, stop, payload, published)
            cells = set(range(start, stop))
            panels = [set(range(i, min(i+width, 6))) for i in range(0, 6, width)]
            exact = any(cells <= panel for panel in panels) if mode == "mark" else (
                     set().union(*(p for p in panels if len(p) == width and p <= cells)) == cells)
            good = 0 <= start < stop <= 6 and exact
            expected = ("geometry-rejected" if not good else
                        "candidate-new" if published and payload == "new" else
                        "inconsistent" if published else "candidate-old")
            self.assertEqual(evaluate(case)[-1], expected)

    def test_every_cut_matches(self):
        cases = [Case("Q", "mark", 3, 0, 2, "new", True),
                 Case("Q", "mark", 3, 1, 4, "new", True),
                 Case("Q", "clear", 3, 0, 6, "mixed", True),
                 Case("Q", "clear", 3, 0, 6, "old", False)]
        for case in cases:
            original = evaluate(case)
            for cut in range(len(original)+1):
                self.assertEqual(resume(case, checkpoint(case, cut)), original)

    def test_wrong_version_or_forged_prefix_rejected(self):
        case = Case("Q", "mark", 2, 0, 2, "new", True)
        note = checkpoint(case, 1)
        self.assertIsNone(resume(replace(case, key="R"), note))
        self.assertIsNone(resume(replace(case, payload="old"), note))
        self.assertIsNone(resume(case, replace(note, prefix=("other",))))
        self.assertIsNone(resume(case, replace(note, edition="other")))

    def test_bad_cut_and_formats(self):
        case = Case("Q", "clear", 2, 0, 2, "old", False)
        with self.assertRaises(ValueError):
            checkpoint(case, 99)
        with self.assertRaises(ValueError):
            replace(case, width=True)
