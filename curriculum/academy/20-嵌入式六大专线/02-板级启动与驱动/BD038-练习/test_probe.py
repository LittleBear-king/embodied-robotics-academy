import itertools
import unittest

from replay import run


class ReplayReview(unittest.TestCase):
    def test_two_calls(self):
        for a, b, first, second in itertools.product(("a", "b"), ("a", "b"), (False, True), (False, True)):
            rows = (("left", "slot", a, first), ("left", "slot", b, second))
            if first:
                expected = (("established", "replayed" if a == b else "conflict"), (("left", "slot", a),), 1)
            elif second:
                expected = (("not-ready", "established"), (("left", "slot", b),), 1)
            else:
                expected = (("not-ready", "not-ready"), (), 0)
            self.assertEqual(run(rows), expected)

    def test_scope(self):
        self.assertEqual(run((("left", "slot", "a", True), ("right", "slot", "a", True))),
                         (("established", "established"), (("left", "slot", "a"), ("right", "slot", "a")), 2))

    def test_history(self):
        self.assertEqual(run((("left", "slot", "a", True),)*5),
                         (("established", *("replayed",)*4), (("left", "slot", "a"),), 1))
        answer = run((("left", "slot", "a", True), ("left", "slot", "b", True),
                      ("left", "slot", "a", False)))
        self.assertEqual(answer, (("established", "conflict", "replayed"), (("left", "slot", "a"),), 1))

    def test_exact_ready(self):
        self.assertEqual(run((("left", "slot", "a", 1),)), (("not-ready",), (), 0))


if __name__ == "__main__":
    unittest.main()
