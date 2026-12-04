from itertools import product
from unittest import TestCase

from wait_plan import Decision, decide


class PaperPlan(TestCase):
    def test_independent_budget_grid(self):
        for now, deadline, cost, credits, delay in product(range(5), range(5), range(4), range(3), range(4)):
            fits = [mark for mark in range(10)
                    if mark >= now and mark + cost <= deadline]
            target = now + delay
            if now > deadline:
                want = Decision("expired", None)
            elif credits == 0:
                want = Decision("attempts-exhausted", None)
            elif target in fits:
                want = Decision("review-ready" if delay == 0 else "retry-candidate", target)
            else:
                want = Decision("no-window", None)
            self.assertEqual(decide("retryable", now, deadline, cost, credits, delay), want)

    def test_pending_action_modes_and_deadline(self):
        self.assertEqual(decide("pending", 3, 9, 2, 1, 4), Decision("await", 7))
        self.assertEqual(decide("pending", 8, 9, 2, 1, 0), Decision("no-window", None))
        self.assertEqual(decide("pending", 7, 9, 2, 1, 0), Decision("await", 7))
        self.assertEqual(decide("ready", 9, 9, 2, 0, 2), Decision("record-ready", None))
        self.assertEqual(decide("ready", 10, 9, 2, 0, 2), Decision("expired", None))

    def test_terminal_evidence_not_retried(self):
        for state in ("denied", "incompatible", "cancelled", "uncertain"):
            self.assertEqual(decide(state, 0, 10, 1, 3, 0),
                             Decision(state, None))
        self.assertEqual(decide("cancelled", 20, 10, 1, 3, 0),
                         Decision("cancelled", None))

    def test_reject_bad_arithmetic_inputs(self):
        for data in [("bogus", 1, 2, 0, 0, 0),
                     ("pending", 1, 2, -1, 0, 0),
                     ("pending", True, 2, 0, 0, 0)]:
            with self.assertRaises(ValueError):
                decide(*data)
