"""Deterministic teaching lifecycle. No ROS nodes, motion, goals or I/O."""
from dataclasses import dataclass, replace
import sys
import unittest

ROLES = ("planner", "controller", "behavior")
ACTION = {"planner": "plan", "controller": "follow-demo", "behavior": "inspect-failure"}


@dataclass(frozen=True)
class Server:
    role: str
    state: str = "unconfigured"
    epoch: int = 0
    ready: bool = False


@dataclass(frozen=True)
class Plan:
    target: str
    planner_epoch: int
    scope: str = "classroom-only"


def transition(s, event):
    if s.role not in ROLES:
        return s, "unknown-role"
    if s.state == "unconfigured" and event == "configure":
        return replace(s, state="inactive"), "configured-not-active"
    if s.state == "inactive" and event == "activate":
        if not s.ready:
            return s, "dependencies-unavailable"
        return replace(s, state="active", epoch=s.epoch+1), "active-in-toy"
    if s.state == "active" and event == "deactivate":
        return replace(s, state="inactive"), "inactive"
    if s.state == "inactive" and event == "cleanup":
        return replace(s, state="unconfigured", ready=False), "unconfigured"
    return s, "transition-not-allowed"


def request(s, action, target, plan=None, planner=None):
    if s.state != "active":
        return "reject-not-active", None
    if not s.ready:
        return "reject-dependency-lost", None
    if ACTION.get(s.role) != action or not target:
        return "reject-unowned-or-invalid-request", None
    if s.role == "planner":
        return "synthetic-plan-ready", Plan(target, s.epoch)
    if s.role == "controller":
        if (planner is None or planner.role != "planner" or planner.state != "active" or
                not planner.ready or plan != Plan(target, planner.epoch)):
            return "reject-stale-or-unbound-path", None
        return "simulated-follow-record-only", None
    return "simulated-diagnosis-record-only", None


def active(role):
    configured, _ = transition(Server(role), "configure")
    return transition(replace(configured, ready=True), "activate")[0]


class Test(unittest.TestCase):
    def test_configured_does_not_accept_action(self):
        s, msg = transition(Server("planner"), "configure")
        self.assertEqual((s.state, msg), ("inactive", "configured-not-active"))
        self.assertEqual(request(s, "plan", "A"), ("reject-not-active", None))
        self.assertEqual(transition(s, "activate"), (s, "dependencies-unavailable"))

    def test_planner_controller_and_behavior_are_not_interchangeable(self):
        p, c, b = (active(role) for role in ROLES)
        state, plan = request(p, "plan", "A")
        self.assertEqual((state, plan), ("synthetic-plan-ready", Plan("A", 1)))
        self.assertEqual(request(c, "follow-demo", "A", plan, p),
                         ("simulated-follow-record-only", None))
        self.assertEqual(request(b, "inspect-failure", "A"), ("simulated-diagnosis-record-only", None))
        self.assertEqual(request(b, "follow-demo", "A", plan, p), ("reject-unowned-or-invalid-request", None))

    def test_deactivation_reactivation_cannot_reuse_old_plan(self):
        p, c = active("planner"), active("controller")
        old = request(p, "plan", "A")[1]
        off = transition(p, "deactivate")[0]
        self.assertEqual(request(off, "plan", "A")[0], "reject-not-active")
        p = transition(off, "activate")[0]
        self.assertEqual(p.epoch, 2)
        self.assertEqual(request(c, "follow-demo", "A", old, p)[0], "reject-stale-or-unbound-path")
        self.assertEqual(request(c, "follow-demo", "wrong-target", request(p, "plan", "A")[1], p)[0],
                         "reject-stale-or-unbound-path")

    def test_dependency_lost_even_when_active(self):
        b = replace(active("behavior"), ready=False)
        self.assertEqual(request(b, "inspect-failure", "A"), ("reject-dependency-lost", None))
        self.assertEqual(transition(b, "configure"), (b, "transition-not-allowed"))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        p, c, b = (active(role) for role in ROLES)
        _, plan = request(p, "plan", "A")
        for r in (request(Server("planner", state="inactive"), "plan", "A"),
                  request(p, "plan", "A"), request(c, "follow-demo", "A", plan, p),
                  request(b, "inspect-failure", "A")):
            print(r)
