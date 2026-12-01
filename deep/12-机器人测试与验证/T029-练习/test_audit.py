"""Independent checks for the bounded synthetic fixture, not for a real robot."""
from dataclasses import replace
from itertools import combinations
import unittest

from minimize_trace import TRACE, matches, observation_vector, simplify


class AuditTests(unittest.TestCase):
    def test_exhaustive_bounded_subsequence_minimum(self):
        baseline = observation_vector(TRACE)
        reduced, _, _ = simplify(TRACE)
        self.assertEqual(len(reduced), 6)
        examined = 0
        for size in range(len(reduced)):
            for seq in combinations(TRACE, size):
                examined += 1
                self.assertFalse(matches(seq, baseline))
        self.assertEqual(examined, 638)
        self.assertEqual([seq for seq in combinations(TRACE, 6) if matches(seq, baseline)], [reduced])

    def test_single_minimal_need_not_be_global_in_a_different_problem(self):
        trace = ("main", "acquire", "release")
        preserved = lambda selection: "main" in selection and (
            ("acquire" in selection) == ("release" in selection)
        )
        self.assertTrue(preserved(trace))
        self.assertFalse(any(preserved(trace[:i] + trace[i+1:]) for i in range(3)))
        self.assertTrue(preserved(("main",)))

    def test_retiming_changes_observation_even_if_order_preserved(self):
        delayed = tuple(replace(e, time=10) if e.ident == "tick" else e for e in TRACE)
        base, alt = observation_vector(TRACE), observation_vector(delayed)
        self.assertNotEqual(base, alt)
        self.assertEqual(alt, (("PASS", "check"),) * 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
