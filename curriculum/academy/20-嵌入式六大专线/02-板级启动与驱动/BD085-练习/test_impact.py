from itertools import product
import unittest
from impact_model import decide, Finding

def s(*xs):
    return frozenset(xs)

class Review(unittest.TestCase):
    def test_six_cards(self):
        at_risk = (s("rice"), s("first"), s("compact"), s("batch"))
        self.assertEqual(decide(at_risk), Finding("in_scope", "in_scope"))
        self.assertEqual(decide(at_risk[:3] + (s("single"),)), Finding("in_scope", "excluded"))
        self.assertEqual(decide((at_risk[0], s("first", "next")) + at_risk[2:]),
                         Finding("unresolved", "unresolved"))
        self.assertEqual(decide((s("bean"), s("first","next"), s("compact","wide"), s("batch","single"))),
                         Finding("excluded", "excluded"))
        self.assertEqual(decide(at_risk[:3] + (s("batch", "single"),)),
                         Finding("in_scope", "unresolved"))
        with self.assertRaises(ValueError):
            decide((at_risk[0], s()) + at_risk[2:])

    def test_independent_worlds(self):
        axes = (("rice","bean"), ("first","next"), ("compact","wide"), ("batch","single"))
        all_worlds = tuple(product(*axes))
        options = [(s(pair[0]), s(pair[1]), s(*pair)) for pair in axes]
        grades = {frozenset((False,)):"excluded",
                  frozenset((True,)):"in_scope",
                  frozenset((True,False)):"unresolved"}
        counts = [[0,0,0], [0,0,0]]
        for evidence in product(*options):
            compatible = [world for world in all_worlds
                          if all(value in mask for value, mask in zip(world, evidence))]
            silicon_membership = frozenset(world[:2] == ("rice", "first") for world in compatible)
            path_membership = frozenset(world == ("rice","first","compact","batch")
                                        for world in compatible)
            observed = decide(evidence)
            self.assertEqual((observed.component, observed.path),
                             (grades[silicon_membership], grades[path_membership]))
            for j, grade in enumerate((observed.component, observed.path)):
                counts[j][("in_scope", "excluded", "unresolved").index(grade)] += 1
        self.assertEqual(counts, [[9,45,27],[1,65,15]])

    def test_evidence_refinement(self):
        axes = (("rice","bean"), ("first","next"), ("compact","wide"), ("batch","single"))
        options = [(s(pair[0]), s(pair[1]), s(*pair)) for pair in axes]
        checks = 0
        for evidence in product(*options):
            before = decide(evidence)
            for i, subset in enumerate(evidence):
                if len(subset) != 2:
                    continue
                for one in subset:
                    after = decide(evidence[:i] + (s(one),) + evidence[i+1:])
                    for branch in ("component","path"):
                        if getattr(before, branch) != "unresolved":
                            self.assertEqual(getattr(before, branch), getattr(after, branch))
                    checks += 1
        self.assertEqual(checks, 216)

    def test_input_boundary(self):
        good = (s("rice"), s("first"), s("compact"), s("batch"))
        for row in ((), good[:3], list(good), ({"rice"},) + good[1:],
                    (s("rice","OTHER"),) + good[1:], (None,) + good[1:]):
            with self.assertRaises(ValueError):
                decide(row)

if __name__ == "__main__":
    unittest.main()
