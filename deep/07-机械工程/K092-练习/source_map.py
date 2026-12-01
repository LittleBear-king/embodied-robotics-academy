"""Purely synthetic source qualification exercise; no web, hardware, or dimensional advice."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Question:
    object_id: str
    revision: str
    attribute: str
    unit: str
    condition: str
    needs: str


@dataclass(frozen=True)
class Evidence:
    source: str
    object_id: str
    revision: str
    attribute: str
    unit: str
    condition: str
    kind: str
    location: str
    bounds: tuple[Q, Q] | None


TARGET = Question("paper-A-C001", "r1", "case-width", "mm", "unloaded", "vendor-drawing")
DRAWING = Evidence("paper-source", "paper-A-C001", "r1", "case-width", "mm",
                   "unloaded", "vendor-drawing", "plate-2:B3", (Q("11.9"), Q("12.1")))
SAMPLE = replace(DRAWING, source="paper-lab", kind="sample-measurement",
                 location="run-07:row-4", bounds=(Q("11.94"), Q("12.04")))


def screen(question, evidence):
    mismatches = tuple(label for label, want, have in (
        ("variant", question.object_id, evidence.object_id),
        ("revision", question.revision, evidence.revision),
        ("attribute", question.attribute, evidence.attribute),
        ("unit", question.unit, evidence.unit),
        ("condition", question.condition, evidence.condition),
        ("kind", question.needs, evidence.kind),
    ) if want != have)
    result = list(mismatches)
    if not evidence.location:
        result.append("location-unknown")
    if evidence.bounds is None:
        result.append("bounds-unknown")
    elif evidence.bounds[0] > evidence.bounds[1]:
        raise ValueError("inverted bounds")
    return tuple(result)


def compare_intervals(a, b):
    if a is None or b is None:
        return "unknown"
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return "overlap-not-equivalence" if lo <= hi else "disjoint-review-required"


class Tests(unittest.TestCase):
    def test_scoped_source_and_scope_reject(self):
        self.assertEqual(screen(TARGET, DRAWING), ())
        mismatched = replace(DRAWING, object_id="paper-A-C002", revision="r2",
                             condition="loaded")
        self.assertEqual(screen(TARGET, mismatched), ("variant", "revision", "condition"))

    def test_single_measurement_does_not_become_a_drawing(self):
        self.assertEqual(screen(TARGET, SAMPLE), ("kind",))
        self.assertEqual(screen(replace(TARGET, needs="sample-measurement"), SAMPLE), ())

    def test_photo_lacks_provenance_and_bound(self):
        photo = replace(DRAWING, kind="photo-estimate", location="", bounds=None)
        self.assertEqual(screen(TARGET, photo), ("kind", "location-unknown", "bounds-unknown"))

    def test_overlap_disjoint_and_boundary(self):
        self.assertEqual(compare_intervals(DRAWING.bounds, SAMPLE.bounds),
                         "overlap-not-equivalence")
        self.assertEqual(compare_intervals(DRAWING.bounds, (Q("12.1"), Q("12.2"))),
                         "overlap-not-equivalence")
        self.assertEqual(compare_intervals(DRAWING.bounds, (Q("12.2"), Q("12.3"))),
                         "disjoint-review-required")
        self.assertEqual(compare_intervals(DRAWING.bounds, None), "unknown")

    def test_cannot_silently_change_units_or_order(self):
        self.assertEqual(screen(TARGET, replace(DRAWING, unit="cm")), ("unit",))
        with self.assertRaises(ValueError):
            screen(TARGET, replace(DRAWING, bounds=(Q(3), Q(2))))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(DRAWING.source, screen(TARGET, DRAWING))
        print(SAMPLE.source, screen(TARGET, SAMPLE))
        print(compare_intervals(DRAWING.bounds, SAMPLE.bounds))
    else:
        unittest.main()
