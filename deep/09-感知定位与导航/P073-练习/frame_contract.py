"""Synthetic TF-like evidence, no broker, ROS or device operations."""
from collections import defaultdict
from dataclasses import dataclass, replace
import sys
import unittest

EXPECTED = {
    ("map", "odom"): ("localization", False),
    ("odom", "base"): ("odometry", False),
    ("base", "sensor"): ("mount-calibration", True),
}


@dataclass(frozen=True)
class Edge:
    parent: str
    child: str
    source: str
    static: bool
    offset: int


BASELINE = (Edge("map", "odom", "localization", False, 10),
            Edge("odom", "base", "odometry", False, 1),
            Edge("base", "sensor", "mount-calibration", True, 3))
LATER = (replace(BASELINE[0], offset=15), replace(BASELINE[1], offset=2), BASELINE[2])


def audit(edges):
    keys, providers = defaultdict(list), defaultdict(list)
    for e in edges:
        keys[(e.parent, e.child)].append(e)
        providers[e.child].append(e.parent)
    notes = []
    for key, rows in keys.items():
        if len(rows) > 1:
            notes.append(("duplicate-edge", key))
        if any((r.source, r.static) != EXPECTED.get(key) for r in rows):
            notes.append(("unexpected-authority-or-kind", key))
    for frame, parents in providers.items():
        if len(set(parents)) > 1:
            notes.append(("multiple-parents", frame))
    for key in EXPECTED:
        if key not in keys:
            notes.append(("missing-edge", key))
    for frame in providers:
        def cycle(node, path):
            return node in path or any(cycle(parent, path | {node}) for parent in providers.get(node, []))
        if cycle(frame, set()):
            notes.append(("cycle-from", frame))
    return tuple(notes)


def sensor_origins(edges):
    if audit(edges):
        return None
    d = {(e.parent, e.child): e.offset for e in edges}
    local = d[("odom", "base")] + d[("base", "sensor")]
    return local, d[("map", "odom")]+local


def temporal(old, new):
    if audit(old) or audit(new):
        return "structurally-unusable"
    before, after = sensor_origins(old), sensor_origins(new)
    values_old = {(e.parent, e.child): e.offset for e in old}
    values_new = {(e.parent, e.child): e.offset for e in new}
    if values_old[("base", "sensor")] != values_new[("base", "sensor")]:
        return "mount-changed-review-version"
    local = after[0]-before[0]
    global_change = after[1]-before[1]
    map_correction = global_change-local
    if abs(local) > 1:
        return "local-motion-model-conflict"
    return local, global_change, map_correction


class Test(unittest.TestCase):
    def test_clean_chain_and_independent_one_dimensional_sums(self):
        self.assertEqual(audit(BASELINE), ())
        self.assertEqual(sensor_origins(BASELINE), (4, 14))
        self.assertEqual(sensor_origins(LATER), (5, 20))
        self.assertEqual(temporal(BASELINE, LATER), (1, 6, 5))

    def test_duplicate_even_when_value_equal(self):
        conflict = BASELINE+(replace(BASELINE[0], source="shadow-publisher"),)
        self.assertIn(("duplicate-edge", ("map", "odom")), audit(conflict))
        self.assertIn(("unexpected-authority-or-kind", ("map", "odom")), audit(conflict))
        self.assertIsNone(sensor_origins(conflict))

    def test_loop_multiple_parent_and_missing_leg(self):
        self.assertIn(("cycle-from", "map"),
                      audit(BASELINE+(Edge("sensor", "map", "impossible", False, 0),)))
        self.assertIn(("multiple-parents", "sensor"),
                      audit(BASELINE+(Edge("map", "sensor", "impossible", False, 0),)))
        self.assertIn(("missing-edge", ("base", "sensor")), audit(BASELINE[:2]))
        self.assertIsNone(sensor_origins(BASELINE[:2]))

    def test_same_structure_not_same_time_validity(self):
        self.assertEqual(temporal(BASELINE, LATER[:2]+(replace(BASELINE[2], offset=4),)),
                         "mount-changed-review-version")
        self.assertEqual(temporal(BASELINE, (LATER[0], replace(LATER[1], offset=8), LATER[2])),
                         "local-motion-model-conflict")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print("clean", audit(BASELINE), sensor_origins(BASELINE), sensor_origins(LATER))
        print("map correction", temporal(BASELINE, LATER))
        print("missing sensor link", audit(BASELINE[:2]))
