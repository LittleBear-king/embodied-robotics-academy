"""Classroom bracket route review; no real manufacturing judgments."""
from dataclasses import dataclass, replace
import unittest


REQUIRED = frozenset({"mount-plane", "hole-pattern", "free-clearance"})


@dataclass(frozen=True)
class Route:
    name: str
    inspect: tuple
    risks: tuple
    steps: tuple
    before: tuple


def audit(route):
    if len(route.steps) != len(set(route.steps)):
        raise ValueError("duplicate fictional step")
    if len(route.inspect) != len(set(route.inspect)):
        raise ValueError("duplicate fictional face")
    pos = {name: i for i, name in enumerate(route.steps)}
    if any(a not in pos or b not in pos for a, b in route.before):
        raise ValueError("unmapped dependency")
    missing = REQUIRED - set(route.inspect)
    wrong_order = tuple((a, b) for a, b in route.before if pos[a] >= pos[b])
    return missing, wrong_order, route.risks


PRINT = Route("paper-print", ("mount-plane", "hole-pattern"),
              ("layer-bias",), ("part-card", "mount-check", "shape-check"),
              (("part-card", "mount-check"), ("mount-check", "shape-check")))
MACHINED = Route("paper-machined", ("mount-plane", "hole-pattern", "free-clearance"),
                 ("ref-transfer",), ("datum-card", "part-card", "check-card"),
                 (("datum-card", "part-card"), ("part-card", "check-card")))
PANEL = Route("paper-panel", ("mount-plane", "hole-pattern", "free-clearance"),
              ("joint-stack",), ("piece-review", "close-space", "inside-review"),
              (("piece-review", "close-space"), ("inside-review", "close-space")))


class Tests(unittest.TestCase):
    def test_three_roles(self):
        self.assertEqual(audit(PRINT), ({"free-clearance"}, (), ("layer-bias",)))
        self.assertEqual(audit(MACHINED), (set(), (), ("ref-transfer",)))
        self.assertEqual(audit(PANEL), (set(), (("inside-review", "close-space"),), ("joint-stack",)))

    def test_paper_reordering_not_risk_removal(self):
        fixed = replace(PANEL, steps=("piece-review", "inside-review", "close-space"))
        self.assertEqual(audit(fixed), (set(), (), ("joint-stack",)))

    def test_more_inspections_not_assembly_order(self):
        wider = replace(PANEL, inspect=PANEL.inspect + ("cosmetic",))
        self.assertEqual(audit(wider)[1], (("inside-review", "close-space"),))

    def test_clear_missing_not_clear_risk(self):
        corrected = replace(PRINT, inspect=PRINT.inspect + ("free-clearance",))
        self.assertEqual(audit(corrected), (set(), (), ("layer-bias",)))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            audit(replace(PANEL, steps=("piece-review", "close-space")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
