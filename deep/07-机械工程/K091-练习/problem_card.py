"""Fictional mechanical problem framing only. No CAD, devices, or release."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Task:
    key: str
    force: Q  # N
    lever: Q  # mm, perpendicular distance
    width_max: Q  # mm
    episode: str


TASK = Task("fixed-knee-one-point", Q(8), Q(25), Q(22), "paper-static")


@dataclass(frozen=True)
class Proposal:
    kind: str
    episode: str
    loaded_width: Q | None
    available_output_nm: Q | None


DIRECT = Proposal("coaxial", "paper-static", Q(18), Q("1/4"))
LINK = Proposal("remote-link", "paper-static", Q(24), None)


def diagnose(task, option):
    if min(task.force, task.lever, task.width_max) <= 0:
        raise ValueError("invalid synthetic load or space")
    moment_nm = task.force*task.lever/1000
    if option.episode != task.episode:
        return "PAPER_ONLY", moment_nm, ("different-load-case",)
    reasons = []
    for value, target, key, bad in (
        (option.loaded_width, task.width_max, "width", lambda x, t: x > t),
        (option.available_output_nm, moment_nm, "moment", lambda x, t: x < t),
    ):
        if value is None:
            reasons.append(f"unknown:{key}")
        elif value < 0:
            raise ValueError("negative synthetic magnitude")
        elif bad(value, target):
            reasons.append(f"outside:{key}")
    return "PAPER_ONLY", moment_nm, tuple(reasons)


class Tests(unittest.TestCase):
    def test_manual_units_and_known_direct(self):
        self.assertEqual(diagnose(TASK, DIRECT), ("PAPER_ONLY", Q("1/5"), ()))

    def test_width_failure_and_moment_unknown_coexist(self):
        self.assertEqual(diagnose(TASK, LINK)[2], ("outside:width", "unknown:moment"))

    def test_equal_limits_and_zero_moment_are_not_unknown(self):
        exact = replace(DIRECT, loaded_width=Q(22), available_output_nm=Q("1/5"))
        self.assertFalse(diagnose(TASK, exact)[2])
        self.assertEqual(diagnose(TASK, replace(exact, available_output_nm=Q(0)))[2],
                         ("outside:moment",))

    def test_comparisons_reject_changed_load_case(self):
        self.assertEqual(diagnose(TASK, replace(DIRECT, episode="paper-dynamic"))[2],
                         ("different-load-case",))

    def test_change_lever_alone_can_defeat_direct_candidate(self):
        _, moment, reason = diagnose(replace(TASK, lever=Q(32)), DIRECT)
        self.assertEqual(moment, Q("32/125"))
        self.assertEqual(reason, ("outside:moment",))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for p in (DIRECT, LINK):
            print(p.kind, diagnose(TASK, p))
    else:
        unittest.main()
