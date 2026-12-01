"""A paper detector coverage table implemented as a pure synthetic program."""
from dataclasses import dataclass
from fractions import Fraction
import sys
import unittest


@dataclass(frozen=True)
class Fixture:
    name: str
    anomaly: bool
    detector_fault: str


TABLE = (
    Fixture("clean", False, "none"),
    Fixture("blind without target", False, "primary silent"),
    Fixture("shared absent without target", False, "shared unavailable"),
    Fixture("target only", True, "none"),
    Fixture("target plus primary silent", True, "primary silent"),
    Fixture("target plus monitor silent", True, "monitor silent"),
    Fixture("target plus shared unavailable", True, "shared unavailable"),
    Fixture("target plus shared stale", True, "shared stale"),
)


def report(f):
    allowed = {"none", "primary silent", "monitor silent", "shared unavailable", "shared stale"}
    if type(f.anomaly) is not bool or f.detector_fault not in allowed:
        raise ValueError("bad fixture")
    if f.detector_fault == "shared unavailable":
        return (None, None)
    value = f.anomaly and f.detector_fault != "shared stale"
    if f.detector_fault == "primary silent":
        return (None, value)
    if f.detector_fault == "monitor silent":
        return (value, None)
    return (value, value)


def coverage(fixtures):
    den = hits = silent = unavailable = partial_health = false_alarm = 0
    for f in fixtures:
        readouts = report(f)
        if f.anomaly:
            den += 1
            if any(x is True for x in readouts):
                hits += 1
                partial_health += None in readouts
            elif all(x is None for x in readouts):
                unavailable += 1
            else:
                silent += 1
        else:
            false_alarm += any(x is True for x in readouts)
    if den == 0:
        raise ValueError("no known positive cases")
    return {
        "positives": den, "hits": hits, "silent": silent, "unavailable": unavailable,
        "hits_with_partial_health": partial_health, "false_alarms": false_alarm,
        "coverage": Fraction(hits, den), "not_detected": Fraction(silent+unavailable, den),
    }


class Checks(unittest.TestCase):
    def test_exact_oracle(self):
        self.assertEqual(tuple(map(report, TABLE)),
                         ((False,False), (None,False), (None,None),
                          (True,True), (None,True), (True,None), (None,None), (False,False)))

    def test_partition_and_denominator(self):
        a = coverage(TABLE)
        self.assertEqual((a["positives"], a["hits"], a["silent"], a["unavailable"]), (5,3,1,1))
        self.assertEqual(a["not_detected"], Fraction(2,5))
        self.assertEqual(a["coverage"], Fraction(3,5))
        self.assertEqual(a["positives"], a["hits"]+a["silent"]+a["unavailable"])

    def test_cannot_hide_loss_by_filtering(self):
        subset = tuple(f for f in TABLE if f.detector_fault != "shared unavailable")
        self.assertEqual(coverage(subset)["coverage"], Fraction(3,4))
        self.assertNotEqual(coverage(TABLE)["coverage"], coverage(subset)["coverage"])

    def test_common_blindness_and_silence_distinct(self):
        self.assertEqual(report(TABLE[7]), report(TABLE[0]))
        self.assertEqual(report(TABLE[6]), report(TABLE[2]))
        self.assertNotEqual(report(TABLE[6]), report(TABLE[7]))

    def test_one_detector_can_observe_but_not_health(self):
        self.assertEqual(coverage(TABLE)["hits_with_partial_health"], 2)
        self.assertEqual(coverage(TABLE)["false_alarms"], 0)

    def test_bad_fixture_or_no_positives(self):
        with self.assertRaises(ValueError):
            report(Fixture("unknown", True, "other"))
        with self.assertRaises(ValueError):
            coverage(TABLE[:3])


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        for f in TABLE:
            print(f.name, "synthetic truth", f.anomaly, "observations", report(f))
        print(coverage(TABLE))
    else:
        sys.exit("use --test or no argument")
