"""Synthetic ASCII map evidence audit. No robot or navigation stack."""
from collections import deque
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Trial:
    grid: tuple[str, ...]
    pose: tuple[int, int]
    goal: tuple[int, int]
    pose_confidence: str
    path: tuple[tuple[int, int], ...] | None


def free(t, cell):
    x, y = cell
    return 0 <= y < len(t.grid) and 0 <= x < len(t.grid[y]) and t.grid[y][x] == "."


def neighbors(p):
    x, y = p
    return ((x+1, y), (x-1, y), (x, y+1), (x, y-1))


def reachable(t):
    pending, seen = deque([t.pose]), {t.pose}
    while pending:
        point = pending.popleft()
        if point == t.goal:
            return True
        for nxt in neighbors(point):
            if nxt not in seen and free(t, nxt):
                seen.add(nxt)
                pending.append(nxt)
    return False


def inspect(t):
    if not t.grid or not t.grid[0] or any(
        len(row) != len(t.grid[0]) or set(row) - {".", "#"} for row in t.grid
    ):
        raise ValueError("map must be nonempty, rectangular, and entirely known")
    if t.pose_confidence not in {"low", "unknown", "supported"}:
        raise ValueError("invalid synthetic pose evidence")
    if t.pose_confidence != "supported" or not free(t, t.pose):
        return "localization", "pose_not_supported"
    if not free(t, t.goal):
        return "map_topology", "goal_not_free"
    if not reachable(t):
        return "map_topology", "start_and_goal_disconnected"
    if t.path is None:
        return "global_path", "missing"
    p = t.path
    if (not p or p[0] != t.pose or p[-1] != t.goal
        or not all(free(t, c) for c in p)
        or not all(b in neighbors(a) for a, b in zip(p, p[1:]))):
        return "global_path", "invalid"
    return "none", "supported_in_toy_scope"


BASE = Trial((".....", "..#..", "....."), (0, 1), (4, 1), "supported",
             ((0, 1), (0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (4, 1)))
BLOCKED = replace(BASE, grid=("..#..", "..#..", "..#.."))
INVALID = replace(BASE, path=((0, 1), (1, 1), (2, 1), (3, 1), (4, 1)))


class Test(unittest.TestCase):
    def test_same_goal_three_first_layers(self):
        cases = ((replace(BASE, pose_confidence="low"), ("localization", "pose_not_supported")),
                 (BLOCKED, ("map_topology", "start_and_goal_disconnected")),
                 (INVALID, ("global_path", "invalid")),
                 (BASE, ("none", "supported_in_toy_scope")))
        for case, expected in cases:
            with self.subTest(case=case):
                self.assertEqual(case.goal, (4, 1))
                self.assertEqual(inspect(case), expected)

    def test_baseline_top_route_can_be_known_without_planner(self):
        top = ((0, 1), (0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (4, 1))
        self.assertTrue(all(BASE.grid[y][x] == "." for x, y in top))
        self.assertEqual(tuple(abs(x-u)+abs(y-v) for (x,y),(u,v) in zip(top,top[1:])),
                         (1, 1, 1, 1, 1, 1))
        self.assertTrue(all(row[2] == "#" for row in BLOCKED.grid))
        self.assertEqual(inspect(replace(BASE, path=None)), ("global_path", "missing"))

    def test_holds_earliest_evidence_and_checks_goal_endpoint(self):
        self.assertEqual(inspect(replace(BLOCKED, pose_confidence="unknown", path=None))[0],
                         "localization")
        self.assertEqual(inspect(replace(BASE, goal=(2, 1))), ("map_topology", "goal_not_free"))
        for path in ((), BASE.path[:-1], ((0, 1), (4, 1))):
            self.assertEqual(inspect(replace(BASE, path=path)), ("global_path", "invalid"))

    def test_unknown_map_not_silent_wall_and_zero_step_is_allowed(self):
        with self.assertRaises(ValueError):
            inspect(replace(BASE, grid=(".....", "..?..", ".....")))
        self.assertEqual(inspect(replace(BASE, goal=BASE.pose, path=(BASE.pose,))),
                         ("none", "supported_in_toy_scope"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for name, trial in (("baseline", BASE), ("low_pose", replace(BASE, pose_confidence="low")),
                            ("static_cut", BLOCKED), ("bad_path", INVALID)):
            print(name, trial.goal, *inspect(trial))
    else:
        raise SystemExit("usage: first_evidence_layer.py [--test]")
