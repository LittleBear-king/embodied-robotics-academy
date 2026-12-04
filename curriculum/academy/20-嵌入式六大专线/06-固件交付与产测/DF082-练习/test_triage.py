from dataclasses import replace
from itertools import permutations, product
import unittest

from triage import Observation, STAGES, diagnose

LOCAL = Observation("one", "duck-paper", 4, "local", 10, True)
LATE = Observation("two", "duck-paper", 4, "service", 8, True)
RETURN = Observation("three", "duck-paper", 4, "return", 12, True)
OLD = Observation("four", "duck-paper", 3, "service", 11, True)


class TriageTests(unittest.TestCase):
    def test_freshness_generation_and_order(self):
        for rows in permutations((LOCAL, LATE, RETURN, OLD, LOCAL)):
            self.assertEqual(diagnose(rows, "duck-paper", 4, (10, 12)), (
                ("service", "unknown"),
                (("local", "yes"), ("service", "unknown"), ("arrival", "unknown"),
                 ("return", "yes")),
                1, ("four", "two"),
            ))

    def test_stale_or_foreign_negative_not_certificate(self):
        rows = (replace(LOCAL, subject="another", positive=False),
                replace(LATE, tick=13, positive=False),
                replace(OLD, event="old-negative", positive=False))
        expected = diagnose(rows, "duck-paper", 4, (10, 12))
        self.assertEqual(expected[0], ("local", "unknown"))
        self.assertEqual(expected[3], ("old-negative", "one", "two"))

    def test_contradictory_or_time_varying_evidence_kept(self):
        negative = replace(LOCAL, event="five", tick=12, positive=False)
        actual = diagnose((LOCAL, negative), "duck-paper", 4, (10, 12))
        self.assertEqual(actual[0], ("local", "mixed"))
        with self.assertRaises(ValueError):
            diagnose((LOCAL, replace(LOCAL, positive=False)), "duck-paper", 4, (10, 12))

    def test_all_visible_is_not_task_confirmation(self):
        rows = [replace(LOCAL, event=stage, stage=stage) for stage in STAGES]
        self.assertIsNone(diagnose(rows, "duck-paper", 4, (10, 12))[0])

    def test_bad_inputs(self):
        choices = (
            ((LOCAL,), "duck-paper", 4, (12, 10)),
            ((LOCAL,), "duck-paper", True, (10, 12)),
            ((replace(LOCAL, stage="send_command"),), "duck-paper", 4, (10, 12)),
            ((replace(LOCAL, positive=1),), "duck-paper", 4, (10, 12)),
        )
        for args in choices:
            with self.subTest(args=args), self.assertRaises(ValueError):
                diagnose(*args)

    def test_independent_square_grid(self):
        count = 0
        marks = {"yes": (True,), "no": (False,), "mixed": (True, False), "unknown": ()}
        for labels in product(marks, repeat=4):
            rows = [Observation(f"{stage}-{i}", "duck-paper", 4, stage, 11, flag)
                    for stage, code in zip(STAGES, labels) for i, flag in enumerate(marks[code])]
            prefix = labels.index(next((x for x in labels if x != "yes"), labels[-1]))
            expected = None if labels == ("yes",) * 4 else (STAGES[prefix], labels[prefix])
            first, matrix, duplicate, rejected = diagnose(rows, "duck-paper", 4, (10, 12))
            self.assertEqual((first, matrix, duplicate, rejected),
                             (expected, tuple(zip(STAGES, labels)), 0, ()))
            count += 1
        self.assertEqual(count, 256)


if __name__ == "__main__":
    unittest.main(verbosity=2)
