"""Independent synthetic end-to-end navigation audit, never a controller."""
from dataclasses import dataclass, replace
from math import atan2, cos, hypot, isfinite, pi, sin
import sys
import unittest


@dataclass(frozen=True)
class Plan:
    rev: str
    xs: tuple[float, ...]
    pivots: bool = False


@dataclass(frozen=True)
class Task:
    tag: str
    rev: str
    plan: Plan
    samples: tuple[float | None, ...]
    final_yaw: float = 0
    allows_pivot: bool = True


def gap(xs):
    # Robot (x(t),0), moving circle center (2.5,t-2.5).
    result = float("inf")
    for t, (a, b) in enumerate(zip(xs, xs[1:])):
        rx, ry, dx, dy = a-2.5, 2.5-t, b-a, -1
        u = min(1, max(0, -(rx*dx+ry*dy)/(dx*dx+dy*dy)))
        result = min(result, hypot(rx+u*dx, ry+u*dy)-0.35)
    return result


def replay(task):
    if not task.tag or not task.rev or not isfinite(task.final_yaw):
        raise ValueError("invalid task identity or yaw")
    if not task.plan.xs or any(not isfinite(v) for v in task.plan.xs):
        raise ValueError("invalid candidate coordinates")
    if task.plan.rev != task.rev:
        path = "unknown"
        plan_reason = "wrong_plan_revision"
    elif task.plan.pivots and not task.allows_pivot:
        path = "conflict"
        plan_reason = "unsupported_pivot"
    elif len(task.plan.xs) < 2 or task.plan.xs[0] != 0 or task.plan.xs[-1] != 5:
        path = "conflict"
        plan_reason = "candidate_endpoint_contract"
    elif gap(task.plan.xs) <= 0:
        path = "conflict"
        plan_reason = "candidate_swept_collision"
    else:
        path = "support"
        plan_reason = "candidate_supported_in_toy"

    if any(v is not None and not isfinite(v) for v in task.samples):
        raise ValueError("invalid trace coordinates")
    final_position_only = bool(task.samples and task.samples[-1] == 5)
    if len(task.samples) < 2 or None in task.samples:
        execution, quality, margin, end_reason = "unknown", "unknown", None, "trace_incomplete"
    else:
        margin = gap(task.samples)
        quality = "conflict" if margin <= 0 else "near" if margin <= 0.10 else "support"
        yaw_error = abs(atan2(sin(task.final_yaw), cos(task.final_yaw)))
        execution = "arrived" if final_position_only and yaw_error <= 0.15 else "not_arrived"
        end_reason = ("final_pose_supported" if execution == "arrived" else
                      "wrong_final_yaw" if final_position_only else "wrong_final_position")
    quality_reason = {"unknown":"no_continuous_trace_certificate", "conflict":"overlap_in_trace",
                      "near":"small_positive_clearance", "support":"clearance_above_toy_band"}[quality]
    if path == "conflict" or quality == "conflict" or execution == "not_arrived":
        status = "conflict"
    elif "unknown" in (path, execution, quality):
        status = "unknown"
    elif quality == "near":
        status = "near_requires_separate_review"
    else:
        status = "toy_evidence_complete"
    return {"id":task.tag,"path":path,"execution":execution,"quality":quality,
            "margin":margin,"position_only":final_position_only,
            "reasons":(plan_reason,end_reason,quality_reason),"status":status}


GUARDED = (0,1,2,2,3,4,5)
CLEAN = Task("clean","m1", Plan("m1",GUARDED), GUARDED)
FALSE = replace(CLEAN, tag="false-arrival", samples=(0,1,2,3,4,5))
MISSING = replace(CLEAN, tag="missing-interval", samples=(0,1,None,2,3,4,5))
PIVOT = replace(CLEAN, tag="no-pivot", plan=Plan("m1",GUARDED,True), allows_pivot=False, samples=())
STALE = replace(CLEAN, tag="stale", plan=Plan("m0",GUARDED), samples=())
YAW = replace(CLEAN, tag="near-wrong-yaw", final_yaw=pi/2)
NEAR = replace(CLEAN, tag="near", samples=(0,1,2.1,2.1,3,4,5))


class Test(unittest.TestCase):
    def test_three_independent_axes_and_clean_margin(self):
        r = replay(CLEAN)
        self.assertEqual((r["path"],r["execution"],r["quality"],r["status"]),
                         ("support","arrived","support","toy_evidence_complete"))
        self.assertAlmostEqual(r["margin"],0.50-0.35)

    def test_arrival_cannot_dismiss_continuous_conflict(self):
        r = replay(FALSE)
        self.assertEqual((r["path"],r["execution"],r["quality"],r["status"]),
                         ("support","arrived","conflict","conflict"))
        self.assertAlmostEqual(r["margin"],-0.35)
        self.assertEqual(r["reasons"][2],"overlap_in_trace")
        altered = replace(CLEAN,plan=Plan("m1",(0,1,2,3,4,5)))
        self.assertEqual(replay(altered)["reasons"][0],"candidate_swept_collision")

    def test_unknown_and_path_conflict_are_not_same(self):
        self.assertTrue(replay(MISSING)["position_only"])
        for task in (MISSING, STALE):
            self.assertEqual(replay(task)["status"],"unknown")
            self.assertIsNone(replay(task)["margin"])
        self.assertEqual(replay(PIVOT)["status"],"conflict")
        self.assertEqual(replay(PIVOT)["reasons"][0],"unsupported_pivot")

    def test_yaw_and_near_not_merged(self):
        self.assertEqual(replay(YAW)["reasons"][1],"wrong_final_yaw")
        self.assertEqual(replay(YAW)["quality"],"support")
        self.assertEqual(replay(NEAR)["status"],"near_requires_separate_review")
        self.assertAlmostEqual(replay(NEAR)["margin"],.05)
        self.assertEqual(replay(replace(CLEAN,final_yaw=2*pi-0.04))["execution"],"arrived")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for case in (CLEAN,FALSE,MISSING,PIVOT,STALE,YAW,NEAR):
            print(replay(case))
    else:
        raise SystemExit("usage: offline_acceptance.py [--test]")
