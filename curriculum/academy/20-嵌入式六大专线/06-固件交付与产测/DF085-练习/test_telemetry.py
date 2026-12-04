from dataclasses import replace
from itertools import permutations, product
import unittest

from telemetry import Slot, Event, snapshot

K = ("paper-duck", 4, 10)
OLD = ("paper-duck", 3, 10)
PAUSE = ("paper-duck", 4, 11)
PLAN = (Slot(K, 12, True), Slot(PAUSE, 13, False))
E = Event("e", K, 13, "normal")


class TelemetryTests(unittest.TestCase):
    def test_due_snapshot_and_later_refresh(self):
        other = Event("other", OLD, 11, "alarm")
        extra = Event("extra", PAUSE, 11, "alarm")
        for rows in permutations((E, E, other, extra)):
            self.assertEqual(snapshot(PLAN, rows, 11), (
                ((K, "pending"), (PAUSE, "not_expected")),
                (0, 2, ("other",), ("extra",), ()),
            ))
            self.assertEqual(snapshot(PLAN, rows, 12)[0][0], (K, "missing"))
            self.assertEqual(snapshot(PLAN, rows, 13), (
                ((K, "reported_normal"), (PAUSE, "not_expected")),
                (1, 0, ("other",), ("extra",), ("e",)),
            ))

    def test_at_deadline_and_invalid(self):
        self.assertEqual(snapshot(PLAN, (replace(E, arrived=12, report="alarm"),), 12),
                         (((K, "reported_alarm"), (PAUSE, "not_expected")),
                          (0, 0, (), (), ())))
        self.assertEqual(snapshot(PLAN, (replace(E, arrived=12, report="invalid"),), 12)[0][0],
                         (K, "invalid_report"))

    def test_conflict_not_last_arrival(self):
        conflict = replace(E, event="other", arrived=14, report="alarm")
        self.assertEqual(snapshot(PLAN, (E, conflict), 13)[0][0], (K, "reported_normal"))
        self.assertEqual(snapshot(PLAN, (E, conflict), 14)[0][0], (K, "ambiguous"))
        with self.assertRaises(ValueError):
            snapshot(PLAN, (E, replace(conflict, event="e")), 14)

    def test_future_or_malformed(self):
        self.assertEqual(snapshot((Slot(K, 12, True),), (), 9)[0][0], (K, "not_due_yet"))
        for plan, seen, cut in [
            ((PLAN[0], PLAN[0]), (E,), 13),
            ((Slot(K, 9, True),), (E,), 13),
            ((Slot(K, 12, 1),), (E,), 13),
            (PLAN, (replace(E, arrived=9),), 13),
            (PLAN, (replace(E, report="healthy"),), 13),
        ]:
            with self.subTest(plan=plan, seen=seen, cut=cut), self.assertRaises(ValueError):
                snapshot(plan, seen, cut)

    def test_independent_case_matrix(self):
        count = 0
        accepted = {"normal": "reported_normal", "alarm": "reported_alarm",
                    "invalid": "invalid_report"}
        for due, when, asof, expected, report in product(
                range(10, 13), range(10, 14), range(9, 14), (False, True),
                ("normal", "alarm", "invalid")):
            row = Slot(K, due, expected)
            message = Event("case", K, when, report)
            if K[-1] > asof:
                conclusion = "not_due_yet"
            elif not expected:
                conclusion = "not_expected"
            elif when in range(10, asof+1):
                conclusion = accepted[report]
            elif asof in range(10, due):
                conclusion = "pending"
            else:
                conclusion = "missing"
            self.assertEqual(snapshot((row,), (message,), asof)[0][0][1], conclusion)
            count += 1
        self.assertEqual(count, 360)


if __name__ == "__main__":
    unittest.main(verbosity=2)
