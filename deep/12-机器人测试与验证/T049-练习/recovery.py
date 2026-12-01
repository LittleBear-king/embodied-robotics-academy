"""Pure fixture: 'displayed' is a paper flag, not a robot command or authorization."""
from dataclasses import dataclass, replace
from itertools import product
import sys
import unittest


@dataclass(frozen=True)
class Snapshot:
    epoch: int = 0
    mode: str = "isolated"
    ready: bool = False
    plan: str | None = None
    used: tuple[str, ...] = ()
    confirmed: bool = False
    displayed: bool = False


@dataclass(frozen=True)
class Event:
    kind: str
    epoch: int
    key: str | None = None


def step(s, event):
    if event.epoch != s.epoch:
        return s, "wrong generation"
    k = event.kind
    if k == "fault":
        return Snapshot(epoch=s.epoch + 1), "new epoch; old evidence discarded"
    if k == "fallback":
        return Snapshot(epoch=s.epoch + 1, mode="readonly preview"), "view only; old evidence discarded"
    if k == "recover" and s.mode in ("isolated", "readonly preview"):
        return replace(s, mode="checking"), "recovery started, no display permission"
    if s.mode != "checking":
        return s, "no candidate change in this mode"
    if k == "health":
        return replace(s, ready=True), "health fixture seen"
    if k == "new plan" and s.ready and type(event.key) is str and event.key:
        if event.key in s.used:
            return s, "plan identity already used in this epoch"
        return replace(s, plan=event.key, used=s.used+(event.key,), confirmed=False), "confirmation now required"
    if k == "confirm" and s.plan is not None and event.key == s.plan:
        return replace(s, confirmed=True), "confirmed current plan"
    if k == "display" and s.ready and s.confirmed and event.key == s.plan:
        return replace(s, mode="reviewable", displayed=True), "paper output allowed"
    return s, "incomplete or mismatched evidence"


def run(events, s=Snapshot()):
    trace = []
    for e in events:
        s, why = step(s, e)
        trace.append((e, s, why))
    return tuple(trace)


def sequence(epoch, key, *kinds):
    return tuple(Event(k, epoch, key if k in {"new plan", "confirm", "display"} else None)
                 for k in kinds)


class Checks(unittest.TestCase):
    def setUp(self):
        self.good = sequence(0, "alpha", "recover", "health", "new plan", "confirm", "display")
        self.full = run(self.good)[-1][1]

    def test_complete_path(self):
        outcomes = [s for _, s, _ in run(self.good)]
        self.assertEqual([s.displayed for s in outcomes], [False]*4+[True])

    def test_old_epoch_cannot_revive(self):
        reset, _ = step(self.full, Event("fault",0))
        self.assertEqual(reset, Snapshot(epoch=1))
        self.assertTrue(all(s == reset for _, s, _ in run(self.good, reset)))
        new = sequence(1, "alpha", "recover", "health", "new plan")
        s = run(new, reset)[-1][1]
        self.assertFalse(run((Event("confirm", 0, "alpha"), Event("display",1,"alpha")), s)[-1][1].displayed)

    def test_old_plan_cannot_confirm_new_one(self):
        s = run(self.good[:4])[-1][1]
        s = step(s, Event("new plan",0,"beta"))[0]
        self.assertFalse(s.confirmed)
        self.assertFalse(run(sequence(0,"alpha","confirm","display"),s)[-1][1].displayed)
        self.assertTrue(run(sequence(0,"beta","confirm","display"),s)[-1][1].displayed)

    def test_within_epoch_identity_not_reused(self):
        s = run(self.good[:4])[-1][1]
        s = step(s, Event("new plan",0,"beta"))[0]
        self.assertEqual(step(s, Event("new plan",0,"alpha"))[0], s)
        ending = run(sequence(0,"alpha","confirm","display"),s)[-1][1]
        self.assertEqual(ending, s)
        self.assertFalse(ending.displayed)

    def test_fallback_does_not_grant_permission(self):
        s, _ = step(self.full, Event("fallback",0))
        self.assertEqual(s, Snapshot(epoch=1, mode="readonly preview"))
        self.assertFalse(run(sequence(1,"alpha","health","new plan","confirm","display"),s)[-1][1].displayed)

    def test_short_sequences_no_bypass(self):
        available = sequence(0, "alpha", "recover", "health", "new plan", "confirm", "display")
        for length in range(5):
            for events in product(available, repeat=length):
                self.assertFalse(any(s.displayed for _, s,_ in run(events)))

    def test_second_fault_and_duplicated_old_fault(self):
        s = step(self.full, Event("fault",0))[0]
        self.assertEqual(step(s, Event("fault",0))[0], s)
        prepared = sequence(1, "alpha", "recover", "health", "new plan")
        s = run(prepared, s)[-1][1]
        reset = step(s, Event("fault",1))[0]
        self.assertEqual(reset, Snapshot(epoch=2))
        self.assertEqual(run(sequence(1,"alpha","confirm","display"),reset)[-1][1], reset)

    def test_recover_twice_not_a_confirmation(self):
        s = run(self.good[:3])[-1][1]
        self.assertEqual(step(s, Event("recover",0))[0], s)
        self.assertFalse(step(s, Event("display",0,"alpha"))[0].displayed)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        first = sequence(0,"alpha","recover","health","new plan","confirm","display")
        second = (Event("fault",0), *first,
                  *sequence(1,"alpha","recover","health","new plan"),
                  Event("confirm",0,"alpha"), Event("display",1,"alpha"),
                  *sequence(1,"alpha","confirm","display"))
        for e,s,w in run(first+second):
            print(e, s, w)
    else:
        sys.exit("use --test or no argument")
