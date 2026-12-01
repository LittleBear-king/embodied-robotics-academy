"""Offline evidence classifier: no navigation or physical-device interface."""
from dataclasses import dataclass
from math import atan2, cos, hypot, isfinite, pi, sin
import sys
import unittest


@dataclass(frozen=True)
class Sample:
    tick: int
    x: float
    y: float
    yaw: float
    rev: str = "map-1:goal-1"


GOAL = (0.0, 0.0, pi)


def read(samples, goal=GOAL):
    s = tuple(samples)
    if len(s) < 2 or s[-1].tick - s[0].tick < 4:
        return "unknown_window", ()
    if (
        not all(q.rev == s[0].rev and all(isfinite(v) for v in (q.x, q.y, q.yaw)) for q in s)
        or any(b.tick-a.tick != 1 for a,b in zip(s,s[1:]))
    ):
        return "unknown_context_or_gap", ()
    gx, gy, target_yaw = goal
    distance = lambda q: hypot(q.x-gx, q.y-gy)
    first, last = distance(s[0]), distance(s[-1])
    yaw_error = abs(atan2(sin(s[-1].yaw-target_yaw), cos(s[-1].yaw-target_yaw)))
    traveled = sum(hypot(b.x-a.x, b.y-a.y) for a,b in zip(s,s[1:]))
    net = first-last
    return_dist = hypot(s[-1].x-s[0].x, s[-1].y-s[0].y)
    report = (last, yaw_error, traveled, net, return_dist)
    if last <= 0.20:
        return ("goal_supported_at_sample" if yaw_error <= 0.15 else "near_goal_wrong_yaw"), report
    if net >= 0.35:
        return "distance_progress", report
    if traveled <= 0.10:
        return "little_translation_no_progress", report
    if return_dist <= 0.12 and traveled >= 2.0:
        return "loop_like_no_progress", report
    return "moving_without_supported_progress", report


def seq(points):
    return tuple(Sample(i,*p) for i,p in enumerate(points))


RING = seq(((1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(1,0,0)))
STILL = seq(((1,0,0),)*5)
NEAR = seq(((0.08,0,0),)*5)
ARRIVED = seq(((0.08,0,-pi+0.04),)*5)
PROGRESS = seq(((1,0,0),(.9,0,0),(.8,0,0),(.7,0,0),(.6,0,0)))


class Test(unittest.TestCase):
    def test_independent_loop_metrics(self):
        from math import sqrt
        state, (distance, _, travel, improvement, ret) = read(RING)
        self.assertEqual(state, "loop_like_no_progress")
        self.assertAlmostEqual(travel, 4*sqrt(2))
        self.assertEqual((distance, improvement, ret), (1,0,0))

    def test_near_not_arrived_and_angle_wrap(self):
        self.assertEqual(read(NEAR)[0], "near_goal_wrong_yaw")
        self.assertEqual(read(ARRIVED)[0], "goal_supported_at_sample")
        self.assertAlmostEqual(read(ARRIVED)[1][1], 0.04)
        self.assertEqual(read(PROGRESS)[0], "distance_progress")

    def test_no_data_not_stuck(self):
        from dataclasses import replace
        self.assertEqual(read(RING[:2])[0], "unknown_window")
        self.assertEqual(read(RING[:2]+RING[3:])[0], "unknown_context_or_gap")
        self.assertEqual(read(RING[:-1]+(replace(RING[-1], rev="map-2:goal-1"),))[0],
                         "unknown_context_or_gap")

    def test_still_middle_return_and_side_motion(self):
        self.assertEqual(read(STILL)[0], "little_translation_no_progress")
        excursion = seq(((1,0,0),(.3,0,0),(.4,0,0),(.6,0,0),(1,0,0)))
        self.assertEqual(read(excursion)[0], "moving_without_supported_progress")
        side = seq(((1,0,0),(1,.3,0),(1,.6,0),(1,.9,0),(1,1.2,0)))
        self.assertEqual(read(side)[0], "moving_without_supported_progress")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for name, samples in (("still",STILL),("ring",RING),("near",NEAR),
                              ("arrived",ARRIVED),("progress",PROGRESS),("gap",RING[:2]+RING[3:])):
            print(name, *read(samples))
    else:
        raise SystemExit("usage: task_progress.py [--test]")
