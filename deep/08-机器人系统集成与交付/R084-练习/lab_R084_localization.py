"""Fictional localization envelopes only; no transports, maps, services, or actuation."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Envelope:
    scene: str
    frame: str
    measured_at: int
    arrived_at: int
    point: tuple
    confidence: F


def view(row, now):
    if row.scene != "paper-episode" or row.frame != "paper-map":
        return "wrong-reference", None
    if not 0 <= row.measured_at <= row.arrived_at <= now:
        return "bad-order", None
    if not 0 <= row.confidence <= 1 or len(row.point) != 2:
        return "bad-value", None
    if now-row.measured_at > 3:
        return "old-observation", None
    if row.confidence < F(3, 4):
        return "weak-evidence", None
    return "paper-candidate", (row.point, row.measured_at, row.frame)


CARD = Envelope("paper-episode", "paper-map", 4, 6, (7, -2), F(3, 4))


class Tests(unittest.TestCase):
    def test_boundary_and_confidence(self):
        self.assertEqual(view(CARD, 7), ("paper-candidate", ((7, -2), 4, "paper-map")))
        self.assertEqual(view(replace(CARD, confidence=F(74, 100)), 7), ("weak-evidence", None))

    def test_recent_arrival_not_fresh(self):
        self.assertEqual(view(replace(CARD, arrived_at=8), 8), ("old-observation", None))

    def test_reject_bad_temporal_order(self):
        for updates in [{"arrived_at": 3}, {"arrived_at": 8}, {"measured_at": -1}]:
            self.assertEqual(view(replace(CARD, **updates), 7), ("bad-order", None))

    def test_wrong_frame_or_scene(self):
        for updates in [{"frame": "paper-local"}, {"scene": "previous"}]:
            self.assertEqual(view(replace(CARD, **updates), 7), ("wrong-reference", None))

    def test_out_of_domain_confidence_or_shape(self):
        for updates in [{"confidence": F(5, 4)}, {"point": (7,)}]:
            self.assertEqual(view(replace(CARD, **updates), 7), ("bad-value", None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
