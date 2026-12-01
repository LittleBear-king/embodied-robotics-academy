"""Offline synthetic finite candidate check, not a navigation controller."""
from dataclasses import dataclass
from math import hypot, isfinite
import sys
import unittest


@dataclass(frozen=True)
class Candidate:
    name: str
    vx: float
    vy: float


@dataclass(frozen=True)
class Scene:
    rev: str = "toy-map-1"
    center: tuple[float, float] = (0.85, 0.0)
    radius: float = 0.15
    known_x: float = 0.95


@dataclass(frozen=True)
class Review:
    name: str
    rev: str
    path: tuple[tuple[float, float], tuple[float, float]]
    clearance: float
    preference: float
    exclusions: tuple[str, ...]


def review(candidate, scene):
    x, y = candidate.vx, candidate.vy  # one synthetic time unit
    if not all(isfinite(v) for v in (x, y, *scene.center, scene.radius, scene.known_x)):
        raise ValueError("nonfinite synthetic input")
    if not scene.rev or scene.radius < 0 or scene.known_x < 0:
        raise ValueError("invalid synthetic scene")
    qx, qy = scene.center
    norm_sq = x*x + y*y
    t = max(0, min(1, (qx*x+qy*y)/norm_sq)) if norm_sq else 0
    clearance = hypot(t*x-qx, t*y-qy)-scene.radius
    exclusions = []
    if hypot(x-0.4, y) > 0.9:
        exclusions.append("speed_transition_not_supported")
    if max(0, x) > scene.known_x:
        exclusions.append("map_coverage_unknown")
    if clearance <= 0:
        exclusions.append("static_collision")
    return Review(candidate.name, scene.rev, ((0,0),(x,y)), clearance, x - 0.3*abs(y),
                  tuple(exclusions))


CANDIDATES = (Candidate("hold",0,0), Candidate("slow",0.35,0), Candidate("side",0.6,0.35),
              Candidate("fast_straight",0.9,0), Candidate("unknown_edge",1.0,0.5),
              Candidate("jump",1.4,-0.2))


def choose(candidates=CANDIDATES, scene=Scene()):
    if len({c.name for c in candidates}) != len(candidates):
        raise ValueError("candidate identity must be unique")
    rows = tuple(review(c, scene) for c in candidates)
    winner = min((r for r in rows if not r.exclusions),
                 key=lambda r: (-r.preference, r.name), default=None)
    return winner, rows


class Test(unittest.TestCase):
    def test_independent_straight_oracles(self):
        _, rows = choose()
        values = {r.name: r for r in rows}
        self.assertAlmostEqual(values["slow"].clearance, 0.35)
        self.assertAlmostEqual(values["fast_straight"].clearance, -0.15)
        self.assertEqual(values["fast_straight"].exclusions, ("static_collision",))

    def test_best_valid_not_best_unconstrained(self):
        winner, rows = choose()
        self.assertEqual(winner.name, "side")
        self.assertEqual(winner.path, ((0,0),(0.6,0.35)))
        self.assertAlmostEqual(winner.preference, 0.495)
        self.assertGreater(max(r.preference for r in rows), winner.preference)
        lookup = {r.name: r.exclusions for r in rows}
        self.assertEqual(lookup["unknown_edge"], ("map_coverage_unknown",))
        self.assertEqual(lookup["jump"], ("speed_transition_not_supported", "map_coverage_unknown", "static_collision"))

    def test_no_winner_does_not_invent_safe_hold(self):
        winner, rows = choose(scene=Scene("toy-closed", (0,0), 0.15, 0.95))
        self.assertIsNone(winner)
        self.assertTrue(all("static_collision" in row.exclusions for row in rows))
        self.assertTrue(all(row.rev == "toy-closed" for row in rows))

    def test_duplicate_input_and_tie_determinism(self):
        with self.assertRaises(ValueError):
            choose(CANDIDATES[:1]*2)
        a, b = Candidate("a",0.10,0), Candidate("b",0.10,0)
        self.assertEqual(choose((b,a))[0], choose((a,b))[0])
        self.assertEqual(choose((a,b))[0].name, "a")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        winner, rows = choose()
        for row in rows:
            print(row.name, row.rev, row.path, round(row.clearance, 6), round(row.preference, 6), row.exclusions)
        print("selected offline", winner.name, winner.path)
        print("all excluded", choose(scene=Scene("toy-closed", (0,0)))[0])
    else:
        raise SystemExit("usage: local_candidate_table.py [--test]")
