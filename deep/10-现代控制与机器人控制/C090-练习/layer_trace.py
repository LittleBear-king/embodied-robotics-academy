"""Synthetic multi-rate offline trace. Diagnostic output only."""
from dataclasses import dataclass, replace
from fractions import Fraction
import sys
import unittest


@dataclass(frozen=True)
class Plan:
    key: str
    state_tick: int
    publish: int
    receive: int
    start: int
    end: int
    epoch: str
    frame: str
    force_start: int
    force_end: int


@dataclass(frozen=True)
class Slot:
    tick: int
    epoch: str
    frame: str
    contact: bool
    normal: int
    mu: Fraction
    force_limit: int
    required: int


BASE = Plan("A", 0, 1, 2, 2, 6, "epoch-1", "world", 3, 11)
LATE = Plan("B", 4, 5, 7, 6, 10, "epoch-1", "world", 9, 9)
TRACE = (
    Slot(2, "epoch-1", "world", True, 20, Fraction(1, 2), 7, 0),
    Slot(4, "epoch-1", "world", True, 20, Fraction(1, 2), 7, 0),
    Slot(5, "epoch-1", "world", True, 20, Fraction(1, 2), 7, 0),
    Slot(6, "epoch-1", "world", False, 0, Fraction(1, 2), 7, 0),
    Slot(7, "epoch-1", "world", True, 6, Fraction(1, 2), 7, 4),
    Slot(8, "epoch-2", "world", True, 20, Fraction(1, 2), 7, 0),
)


def review(slot, plans, max_state_age=6):
    arriving = [p for p in plans if p.receive <= slot.tick]
    identical = [p for p in arriving if (p.epoch, p.frame) == (slot.epoch, slot.frame)]
    admissible = [p for p in identical
                  if p.state_tick <= p.publish <= p.receive <= slot.tick
                  and p.start <= slot.tick <= p.end
                  and slot.tick-p.state_tick <= max_state_age
                  and p.start < p.end]
    if not admissible:
        return ("interface", "identity" if arriving and not identical else "no-current-plan")
    p = max(admissible, key=lambda z: (z.state_tick, z.publish, z.key))
    ratio = Fraction(slot.tick-p.start, p.end-p.start)
    intent = p.force_start + ratio*(p.force_end-p.force_start)
    cap = min(slot.mu*slot.normal, slot.force_limit) if slot.contact else Fraction(0)
    if abs(slot.required) > cap:
        return ("local-hard", p.key, intent, cap)
    local = max(-cap, min(cap, intent))
    # Required is a hard magnitude floor only when nonzero; it fixes direction.
    if slot.required > 0:
        local = max(slot.required, local)
    elif slot.required < 0:
        local = min(slot.required, local)
    return ("match" if intent == local else "local-soft", p.key, intent, local)


class Tests(unittest.TestCase):
    def test_exact_interpolation_and_soft_projection(self):
        self.assertEqual([review(s, [BASE, LATE]) for s in TRACE[:3]],
                         [("match", "A", 3, 3), ("match", "A", 7, 7),
                          ("local-soft", "A", 9, 7)])

    def test_unreceived_intent_does_not_leak_and_contact_gates(self):
        self.assertEqual(review(TRACE[3], [BASE, LATE]), ("local-soft", "A", 11, 0))

    def test_local_hard_failure_is_not_soft_clipping(self):
        self.assertEqual(review(TRACE[4], [BASE, LATE]), ("local-hard", "B", 9, 3))
        s = replace(TRACE[4], required=-2)
        self.assertEqual(review(s, [BASE, LATE]), ("local-soft", "B", 9, -2))

    def test_epoch_frame_age(self):
        self.assertEqual(review(TRACE[5], [BASE, LATE]), ("interface", "identity"))
        self.assertEqual(review(replace(TRACE[0], frame="body"), [BASE]),
                         ("interface", "identity"))
        self.assertEqual(review(TRACE[2], [BASE], max_state_age=4),
                         ("interface", "no-current-plan"))

    def test_late_valid_does_not_overwrite_fresher_snapshot(self):
        older = replace(LATE, key="older", state_tick=1, publish=3, receive=4, start=2)
        self.assertEqual(review(TRACE[1], [BASE, older, LATE]), ("local-soft", "older", 9, 7))
        fresher = replace(BASE, state_tick=2, publish=2)
        self.assertEqual(review(TRACE[1], [fresher, older, LATE]), ("match", "A", 7, 7))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for item in TRACE:
            print(f"tick={item.tick}: {review(item, [BASE, LATE])}")
    else:
        unittest.main()
