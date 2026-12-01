"""Fictional paths for a classroom section diagram. No installation instructions."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Section:
    route: tuple
    supported_pairs: frozenset
    service_faces: frozenset
    blocked_faces: frozenset
    evidence_needed: frozenset


def review(section, required_access):
    if len(section.route) < 2 or len(section.route) != len(set(section.route)):
        raise ValueError("invalid synthetic section path")
    needed = set(zip(section.route, section.route[1:]))
    missed_transfers = needed - section.supported_pairs
    unavailable = required_access - (section.service_faces - section.blocked_faces)
    return missed_transfers, unavailable, section.evidence_needed


THREADED = Section(("cover", "fastener", "insert", "housing"),
                   frozenset({("cover", "fastener"), ("fastener", "insert"), ("insert", "housing")}),
                   frozenset({"front", "rear"}), frozenset({"rear"}),
                   frozenset({"pullout", "repeat", "material"}))
PRESS = Section(("cover", "rim", "housing"),
                frozenset({("cover", "rim")}),
                frozenset({"front", "rear"}), frozenset({"front"}),
                frozenset({"contact", "repeat", "material"}))


class Tests(unittest.TestCase):
    def test_two_distinct_load_paths_and_access(self):
        self.assertEqual(review(THREADED, {"front"}), (set(), set(), {"pullout", "repeat", "material"}))
        self.assertEqual(review(PRESS, {"front"}), ({("rim", "housing")}, {"front"},
                                                  {"contact", "repeat", "material"}))

    def test_access_change_no_transfer_improvement(self):
        clear = replace(PRESS, blocked_faces=frozenset())
        self.assertEqual(review(clear, {"front"})[:2], ({("rim", "housing")}, set()))

    def test_documenting_connection_no_rating(self):
        complete = replace(PRESS, supported_pairs=PRESS.supported_pairs | {("rim", "housing")})
        self.assertEqual(review(complete, {"front"}), (set(), {"front"},
                                                       {"contact", "repeat", "material"}))

    def test_service_task_can_change_with_same_path(self):
        self.assertEqual(review(THREADED, {"rear"})[1], {"rear"})
        self.assertEqual(review(THREADED, {"front"})[0], review(THREADED, {"rear"})[0])

    def test_invalid_cycle_rejected(self):
        with self.assertRaises(ValueError):
            review(replace(THREADED, route=("cover", "housing", "cover")), {"front"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
