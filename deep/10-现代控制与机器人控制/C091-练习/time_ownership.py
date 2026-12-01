"""Synthetic timestamp-role and bounded calibration audit; no clock or I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest

ROLES = ("sample", "dequeue", "command-ready", "applied")
DOMAINS = ("sensor", "gateway", "compute", "drive")


@dataclass(frozen=True)
class Map:
    slope: Q
    offset: Q
    uncertainty: Q
    start: int
    stop: int
    epoch: str = "epoch-A"


@dataclass(frozen=True)
class Event:
    role: str
    domain: str
    tick: int
    sequence: int
    epoch: str = "epoch-A"


CAL = {
    "sensor": Map(Q(2), Q(-100), Q(1), 50, 120),
    "gateway": Map(Q(1), Q(-1000), Q(2), 1000, 1200),
    "compute": Map(Q(1, 2), Q(-10), Q(1), 20, 300),
    "drive": Map(Q(3, 2), Q(-30), Q(3), 20, 130),
}
TRACE = (
    Event("sample", "sensor", 100, 42),
    Event("dequeue", "gateway", 1108, 42),
    Event("command-ready", "compute", 248, 42),
    Event("applied", "drive", 100, 42),
)


def audit(events, mappings):
    if len(events) != len(ROLES):
        raise ValueError("wrong chain length")
    pairs = tuple(zip(ROLES, DOMAINS))
    for event, (role, domain) in zip(events, pairs):
        if (event.role, event.domain) != (role, domain):
            raise ValueError("wrong event role or timestamp owner")
        if (event.epoch, event.sequence) != (events[0].epoch, events[0].sequence):
            raise ValueError("wrong chain epoch or sequence")

    windows = []
    for event in events:
        mapping = mappings[event.domain]
        if (mapping.epoch != event.epoch or not mapping.start <= event.tick <= mapping.stop
                or mapping.slope <= 0 or mapping.uncertainty < 0):
            raise ValueError("invalid calibration for event")
        center = mapping.slope*event.tick+mapping.offset
        windows.append((center-mapping.uncertainty, center+mapping.uncertainty))

    # Need a simultaneous nondecreasing assignment, not merely adjacent pairs.
    earliest = windows[0][0]
    for lower, upper in windows[1:]:
        earliest = max(earliest, lower)
        if earliest > upper:
            raise ValueError("causally impossible chain")

    def difference(a, b):
        return max(0, b[0]-a[1]), b[1]-a[0]

    segments = tuple(difference(a, b) for a, b in zip(windows, windows[1:]))
    end_to_end = difference(windows[0], windows[-1])
    return tuple(windows), segments, end_to_end


class Tests(unittest.TestCase):
    def test_center_conversion_and_endpoint_check(self):
        windows, parts, e2e = audit(TRACE, CAL)
        self.assertEqual(windows, ((99, 101), (106, 110), (113, 115), (117, 123)))
        self.assertEqual(parts, ((5, 11), (3, 9), (2, 10)))
        self.assertEqual(e2e, (16, 24))
        self.assertEqual(sum(high for _, high in parts), 30)

    def test_unmatching_outcome_not_allowed(self):
        for bad in (replace(TRACE[3], role="tx-queue"),
                    replace(TRACE[3], domain="compute"),
                    replace(TRACE[3], sequence=43),
                    replace(TRACE[3], epoch="reboot")):
            with self.assertRaises(ValueError):
                audit(TRACE[:3]+(bad,), CAL)

    def test_mapping_expired_or_missing(self):
        with self.assertRaises(ValueError):
            audit(TRACE[:-1]+(replace(TRACE[-1], tick=131),), CAL)
        with self.assertRaises(KeyError):
            audit(TRACE, {k: v for k, v in CAL.items() if k != "drive"})

    def test_overlapping_windows_are_not_negative_delays(self):
        altered = TRACE[:3]+(replace(TRACE[-1], tick=95),)
        _, parts, e2e = audit(altered, CAL)
        self.assertEqual(parts[-1], (0, Q(5, 2)))
        self.assertEqual(e2e, (Q(17, 2), Q(33, 2)))

    def test_pairwise_possible_but_globally_impossible(self):
        # [10,10], [0,12], [1,9], [10,10] satisfy adjacent existential tests.
        centers = ((10, 0), (6, 6), (5, 4), (10, 0))
        maps = {e.domain: Map(Q(1), Q(c-e.tick), Q(u), e.tick, e.tick)
                for e, (c, u) in zip(TRACE, centers)}
        with self.assertRaisesRegex(ValueError, "causally impossible"):
            audit(TRACE, maps)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for label, values in zip(("windows", "stages", "end-to-end"), audit(TRACE, CAL)):
            print(label, values)
    else:
        unittest.main()
