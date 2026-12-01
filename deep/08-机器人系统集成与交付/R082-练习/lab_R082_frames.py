"""Purely symbolic mechanical import drawing audit using fictional dimensions."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Drawing:
    subject: str
    revision: str
    frame: str
    source_sign: int
    zero_source: int
    lever: tuple
    unit: str
    clear_interval: tuple
    paper_mark: str


def inspect(d, expected_revision, tested_source):
    if d.revision != expected_revision or d.subject != "toy-link":
        return "identity-unknown", (), None
    if (d.frame != "base" or type(d.source_sign) is not int or d.source_sign not in (-1, 1)
            or d.unit not in {"grid", "half-grid"} or d.paper_mark != "worksheet-checked"):
        return "incomplete-drawing", (), None
    a, b = d.clear_interval
    if a >= b or not a <= 0 <= b or len(d.lever) != 2:
        return "incomplete-drawing", (), None
    posed = tuple(d.source_sign * (x-d.zero_source) for x in tested_source)
    scale = F(1) if d.unit == "grid" else F(1, 2)
    # Fictional vertical load uses only horizontal signed moment arm.
    arm = d.lever[0] * scale
    return ("paper-in-range" if all(a <= x <= b for x in posed) and posed
            else "paper-out-of-range"), posed, arm


DRAWING = Drawing("toy-link", "r1", "base", -1, 3, (4, 9), "half-grid", (-2, 3),
                  "worksheet-checked")


class Tests(unittest.TestCase):
    def test_negative_axis_and_nonzero_origin(self):
        self.assertEqual(inspect(DRAWING, "r1", (3, 1, 5)), ("paper-in-range", (0, 2, -2), F(2)))

    def test_positive_axis_changes_asymmetric_boundary(self):
        self.assertEqual(inspect(DRAWING, "r1", (0,)), ("paper-in-range", (3,), F(2)))
        d = Drawing(**{**DRAWING.__dict__, "source_sign": 1})
        self.assertEqual(inspect(d, "r1", (0,)), ("paper-out-of-range", (-3,), F(2)))

    def test_wrong_revision_rejected_before_geometry(self):
        self.assertEqual(inspect(DRAWING, "r2", (3,)), ("identity-unknown", (), None))

    def test_wrong_frame_or_incomplete_mark(self):
        for key, value in [("frame", "unknown"), ("paper_mark", "none"), ("clear_interval", (1, 2))]:
            d = Drawing(**{**DRAWING.__dict__, key: value})
            self.assertEqual(inspect(d, "r1", (3,)), ("incomplete-drawing", (), None))

    def test_vertical_offset_does_not_change_horizontal_arm(self):
        d = Drawing(**{**DRAWING.__dict__, "lever": (4, -90)})
        self.assertEqual(inspect(d, "r1", (3,))[2], F(2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
