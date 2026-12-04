import unittest
from itertools import product
from handoff_model import EXAMPLES, Fact, Report, review

AXES = ("binding","ready","handoff")
def records(c, statuses):
    return tuple(Fact(c,s,v) for s,v in zip(AXES,statuses))

class Review(unittest.TestCase):
    def test_three_stories(self):
        summaries = tuple(review(case, data) for case,data in EXAMPLES)
        self.assertEqual(summaries,(
            Report("binding","contrary",(),("binding",),("ready","handoff")),
            Report("handoff","contrary",("binding","ready"),("handoff",),()),
            Report("handoff","unknown",("binding","ready"),(),("handoff",))))
        self.assertNotEqual(summaries[1].state,summaries[2].state)

    def test_independent_boundary(self):
        # For each candidate prefix length, ask whether ALL prior stages were supported.
        totals = [0,0,0,0]
        for vector in product(("supported","contrary","unknown"),repeat=3):
            is_prefix = [all(vector[i] == "supported" for i in range(k)) for k in range(4)]
            boundary = sum(is_prefix)-1
            key = AXES[boundary] if boundary<3 else None
            recorded = review("paper-X",records("paper-X",vector))
            expected = Report(key,vector[boundary] if key else "synthetic_chain",AXES[:boundary],
                              tuple(s for s,v in zip(AXES,vector) if v=="contrary"),
                              tuple(s for s,v in zip(AXES,vector) if v=="unknown"))
            self.assertEqual(recorded,expected)
            totals[boundary] += 1
        self.assertEqual(totals,[18,6,2,1])

    def test_earliest_gap_not_last_error(self):
        later = (Fact("A","handoff","contrary"),)
        self.assertEqual(review("A",later),Report("binding","unknown",(),("handoff",),("binding","ready")))
        good = records("A",("supported",)*3)
        self.assertEqual(review("A",good),review("A",good[::-1]))

    def test_invalid_scope_or_duplicate(self):
        a = Fact("A","binding","supported")
        for bad in ([a], (a,a), (a,Fact("B","ready","supported")),
                    (Fact("A","unallowed","supported"),),(Fact("A","ready","yes"),)):
            with self.assertRaises(ValueError):
                review("A",bad)

if __name__ == "__main__":
    unittest.main()
