"""Offline paper gate on supplied fiction; no fault injection outside this list."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Frame:
    tick: int
    link_seen: bool
    position_at: int | None
    paper_review: bool


def audit(frames):
    states = []
    last = -1
    armed = False  # means one consecutive complete paper frame was seen
    for f in frames:
        if f.tick <= last or f.tick < 0:
            raise ValueError("strict fictional tick order required")
        last = f.tick
        if not f.link_seen:
            outcome = "wait-link"
        elif f.position_at is None or not 0 <= f.position_at <= f.tick or f.tick-f.position_at > 2:
            outcome = "wait-fresh-evidence"
        elif not f.paper_review:
            outcome = "wait-review"
        elif not armed:
            states.append("paper-first-complete")
            armed = True
            continue
        else:
            states.append("paper-eligible")
            continue
        states.append(outcome)
        armed = False
    return tuple(states)


class Tests(unittest.TestCase):
    def test_link_then_age_then_review_then_eligible(self):
        rows = [Frame(4, False, 0, True), Frame(5, True, 0, True),
                Frame(6, True, 6, False), Frame(7, True, 7, True), Frame(8, True, 8, True)]
        self.assertEqual(audit(rows), ("wait-link", "wait-fresh-evidence", "wait-review",
                                        "paper-first-complete", "paper-eligible"))

    def test_no_link_dominates_even_with_fresh_pos(self):
        self.assertEqual(audit([Frame(3, False, 3, True)]), ("wait-link",))

    def test_reset_on_later_gap(self):
        rows = [Frame(2, True, 2, True), Frame(3, False, 3, True),
                Frame(4, True, 4, True), Frame(5, True, 5, True)]
        self.assertEqual(audit(rows), ("paper-first-complete", "wait-link",
                                        "paper-first-complete", "paper-eligible"))

    def test_future_or_missing_not_fresh(self):
        self.assertEqual(audit([Frame(4, True, 5, True), Frame(5, True, None, True)]),
                         ("wait-fresh-evidence", "wait-fresh-evidence"))

    def test_duplicate_time_rejected(self):
        with self.assertRaises(ValueError):
            audit([Frame(2, True, 2, True), Frame(2, True, 2, True)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
