"""Read and classify synthetic traces; no robot, services or network."""
from dataclasses import dataclass
import argparse
import unittest


@dataclass(frozen=True)
class Trace:
    claimed_layer: str
    cancel_ms: int
    observation_end_ms: int
    emissions_ms: tuple[int, ...]
    last_marker_ms: int | None
    uncertainty_ms: int | None
    complete: bool


FIXTURES = (
    Trace("MIL", 100, 160, (90,), 114, 0, True),
    Trace("SIL", 100, 160, (90, 101), 114, 0, True),
    Trace("PIL", 100, 160, (90,), 118, 4, True),
    Trace("HIL", 100, 160, (90,), None, None, True),
    Trace("FIELD", 100, 144, (90,), 110, 2, False),
)


def assess(trace):
    c = trace.cancel_ms
    if (trace.observation_end_ms < c
        or any(t > trace.observation_end_ms for t in trace.emissions_ms)
        or (trace.last_marker_ms is not None
            and not c <= trace.last_marker_ms <= trace.observation_end_ms)
        or (trace.uncertainty_ms is not None and trace.uncertainty_ms < 0)):
        raise ValueError("fixture timestamps outside declared trace")
    known_emission = any(c <= t <= c + 50 for t in trace.emissions_ms)
    if known_emission:
        quiet = "FAIL"
    elif not trace.complete or trace.observation_end_ms < c + 50:
        quiet = "NO_EVIDENCE"
    else:
        quiet = "PASS"
    if (not trace.complete or trace.observation_end_ms < c + 20
        or trace.last_marker_ms is None or trace.uncertainty_ms is None):
        timing = "NO_EVIDENCE"
    else:
        center = trace.last_marker_ms - c
        u = trace.uncertainty_ms
        timing = ("PASS" if center + u <= 20 else
                  "FAIL" if center - u > 20 else "INCONCLUSIVE")
    return quiet, timing


class FixtureTest(unittest.TestCase):
    def test_layers_do_not_promote_evidence(self):
        self.assertEqual([assess(t) for t in FIXTURES],
                         [("PASS", "PASS"), ("FAIL", "PASS"),
                          ("PASS", "INCONCLUSIVE"), ("PASS", "NO_EVIDENCE"),
                          ("NO_EVIDENCE", "NO_EVIDENCE")])
        record = FIXTURES[-1]
        for label in ("MIL", "SIL", "PIL", "HIL", "FIELD"):
            self.assertEqual(assess(Trace(label, record.cancel_ms,
                                        record.observation_end_ms,
                                        record.emissions_ms,
                                        record.last_marker_ms,
                                        record.uncertainty_ms,
                                        record.complete)), assess(record))

    def test_inclusive_boundaries(self):
        self.assertEqual(assess(Trace("test", 100, 150, (), 117, 3, True)),
                         ("PASS", "PASS"))
        for t in (100, 150):
            self.assertEqual(assess(Trace("test", 100, 151, (t,), 115, 0, True))[0], "FAIL")
        self.assertEqual(assess(Trace("test", 100, 151, (151,), 115, 0, True))[0], "PASS")

    def test_certified_late(self):
        self.assertEqual(assess(Trace("test", 100, 150, (), 125, 2, True)),
                         ("PASS", "FAIL"))

    def test_positive_failure_survives_missing_trace(self):
        self.assertEqual(assess(Trace("test", 100, 135, (105,), None, None, False)),
                         ("FAIL", "NO_EVIDENCE"))

    def test_truncated_clean_window_does_not_pass(self):
        self.assertEqual(assess(Trace("test", 100, 149, (), 115, 0, True)),
                         ("NO_EVIDENCE", "PASS"))

    def test_uncertainty_missing_or_invalid(self):
        self.assertEqual(assess(Trace("test", 100, 150, (), 111, None, True))[1], "NO_EVIDENCE")
        with self.assertRaises(ValueError):
            assess(Trace("test", 100, 150, (), 111, -1, True))
        with self.assertRaises(ValueError):
            assess(Trace("test", 100, 150, (156,), 111, 0, True))
        with self.assertRaises(ValueError):
            assess(Trace("test", 100, 150, (), 156, 0, True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(FixtureTest)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    print("SYNTHETIC ACCOUNTING ONLY, no actual test layers executed")
    for trace in FIXTURES:
        print(trace.claimed_layer, *assess(trace))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
