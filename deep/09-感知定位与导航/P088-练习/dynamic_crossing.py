"""Synthetic known truth vs available observations, no robot interface."""
from dataclasses import dataclass
from math import hypot
import sys
import unittest


RADIUS, NEAR, GOAL, DEADLINE = 0.35, 0.10, 5.0, 6


def obstacle(t):
    return 2.5, t-2.5


def interval_gap(a, b, obs0, obs1):
    """Exact minimum signed separation of two linear segment motions."""
    rx, ry = a-obs0[0], -obs0[1]
    dx, dy = b-obs1[0]-rx, -obs1[1]-ry
    dd = dx*dx+dy*dy
    u = max(0, min(1, -(rx*dx+ry*dy)/dd)) if dd else 0
    return hypot(rx+u*dx, ry+u*dy)-RADIUS


@dataclass(frozen=True)
class Report:
    path: tuple[float, ...]
    reasons: tuple[str, ...]
    gaps: tuple[float, ...]
    collisions: int
    near: int
    arrived: bool
    timed_out: bool
    truth_label: str


def audit(path, reasons):
    if len(reasons)+1 != len(path) or len(reasons) > DEADLINE:
        raise ValueError("invalid synthetic history")
    gaps = tuple(interval_gap(a,b,obstacle(t),obstacle(t+1))
                 for t,(a,b) in enumerate(zip(path,path[1:])))
    collisions = sum(g <= 0 for g in gaps)
    near = sum(0 < g <= NEAR for g in gaps)
    arrived = path[-1] == GOAL
    timeout = not arrived and len(reasons) == DEADLINE
    label = ("false_success" if collisions and arrived else "collision_without_arrival" if collisions
             else "arrived_with_truth_clear" if arrived else "timeout" if timeout else "open")
    return Report(tuple(path), tuple(reasons), gaps, collisions, near, arrived, timeout, label)


def run(policy, missing=frozenset()):
    if policy not in {"guarded", "unguarded"}:
        raise ValueError("unexpected toy policy")
    x, history, reasons = 0, [0], []
    for t in range(DEADLINE):
        candidate = min(GOAL, x+1)
        if policy == "guarded" and t in missing:
            reason = "pause_unknown"
        elif policy == "guarded":
            now = obstacle(t)  # visible synthetic sample
            predicted = (now[0], now[1]+1)  # fixed toy velocity, no future oracle
            if interval_gap(x, candidate, now, predicted) <= 0:
                reason = "pause_predicted_intersection"
            else:
                x, reason = candidate, "advance_supported_in_toy"
        else:
            x, reason = candidate, "advance_without_check"
        history.append(x)
        reasons.append(reason)
        if x == GOAL:
            break
    return audit(history,reasons)


class Test(unittest.TestCase):
    def test_between_frame_collision_and_false_success(self):
        self.assertLess(interval_gap(2,3,(2.5,-0.5),(2.5,0.5)), 0)
        self.assertGreater(hypot(.5,.5)-RADIUS,0)
        report = run("unguarded")
        self.assertEqual(report.path,(0,1,2,3,4,5))
        self.assertEqual(report.truth_label,"false_success")
        self.assertAlmostEqual(min(report.gaps),-RADIUS)

    def test_verified_pause_has_independent_minimum(self):
        report = run("guarded")
        self.assertEqual(report.path,(0,1,2,2,3,4,5))
        self.assertEqual(report.reasons.count("pause_predicted_intersection"),1)
        self.assertAlmostEqual(min(report.gaps), .50-RADIUS)
        self.assertEqual((report.collisions,report.near,report.arrived),(0,0,True))

    def test_missing_is_unknown_and_timeout_distinct(self):
        report = run("guarded",{2,3})
        self.assertEqual(report.path,(0,1,2,2,2,3,4))
        self.assertEqual(report.reasons[2:4],("pause_unknown","pause_unknown"))
        self.assertEqual((report.collisions,report.arrived,report.timed_out),(0,False,True))

    def test_grazing_is_not_collision_nor_clear_of_buffer(self):
        report = audit((0,1,2.1,2.1,3,4,5), ("held_fixture",)*6)
        self.assertAlmostEqual(min(report.gaps),.05)
        self.assertEqual((report.near,report.collisions),(1,0))
        self.assertEqual(report.truth_label,"arrived_with_truth_clear")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for name, report in (("unguarded",run("unguarded")), ("guarded",run("guarded")),
                            ("missing",run("guarded",{2,3})),
                            ("grazing",audit((0,1,2.1,2.1,3,4,5),("held_fixture",)*6))):
            print(name, report.truth_label, report.path, report.reasons,
                  round(min(report.gaps),6), report.collisions, report.near, report.timed_out)
    else:
        raise SystemExit("usage: dynamic_crossing.py [--test]")
