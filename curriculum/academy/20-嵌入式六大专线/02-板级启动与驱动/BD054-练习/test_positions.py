from itertools import product
from unittest import TestCase

from positions import Slot, View, layout, select


class PaperPositions(TestCase):
    def test_independent_role_grid(self):
        for prefix, waiting, count, tail in product(range(1, 4), range(4), range(1, 4), range(3)):
            opening = tuple(Slot("ask", "ignore") for _ in range(prefix))
            body = (Slot("placeholder", "ignore"),) * waiting
            payload = (Slot("placeholder", "value"),) * count
            ending = (Slot("placeholder", "status"),) * tail
            plan = layout(prefix, waiting, count, tail)
            self.assertEqual(plan, opening + body + payload + ending)
            symbols = tuple(str(i) for i in range(len(plan)))
            begin = prefix + waiting
            self.assertEqual(select(plan, symbols, True, True),
                             View("complete", symbols[begin:begin+count], symbols[begin+count:]))

    def test_all_occurrences_may_have_same_value(self):
        plan = layout(2, 1, 2, 1)
        self.assertEqual(select(plan, ("X",)*6, True, True), View("complete", ("X", "X"), ("X",)))
        self.assertEqual(select(plan, (None, None, None, "X", "X", "X"), True, True),
                         View("complete", ("X", "X"), ("X",)))

    def test_no_reindexing_or_data_on_missing_evidence(self):
        plan = layout(1, 1, 2, 1)
        self.assertEqual(select(plan, ("A", "B", None, "D", "E"), True, True),
                         View("incomplete"))
        self.assertEqual(select(plan, ("A", "B", "C", "D"), True, True), View("misaligned"))
        for aligned, scoped in [(False, True), (True, None), (None, False)]:
            self.assertEqual(select(plan, ("A", "B", "C", "D", "E"), aligned, scoped),
                             View("unproved"))

    def test_nonempty_contracts(self):
        for params in [(0, 0, 1, 0), (1, -1, 1, 0), (1, 0, 0, 0), (True, 0, 1, 0)]:
            with self.assertRaises(ValueError):
                layout(*params)
