"""Abstract event review; no physical calibration or release."""
import sys
import unittest
from dataclasses import dataclass, replace
from collections import Counter


@dataclass(frozen=True)
class Event:
    tick: int = 10
    cal_start: int = 0
    cal_end: int = 12  # end excluded
    fixture: str = "v2"
    cal_fixture: str = "v2"
    sample: str | None = "B-edge"
    reference: str = "B-edge"
    sample_end: int = 11
    drift: int | None = 2  # signed synthetic ticks, not physical units
    changed_since_cal: bool = False


def classify(e):
    hold, pending = [], []
    cal_ok = (e.cal_start <= e.tick < e.cal_end
              and e.fixture == e.cal_fixture and not e.changed_since_cal)
    if not cal_ok:
        hold.append("cycle_invalid")
    sample_ok = e.sample is not None and e.sample == e.reference and e.tick < e.sample_end
    if e.sample is None:
        pending.append("identity_missing")
    elif e.sample != e.reference:
        hold.append("wrong_sample")
    if e.tick >= e.sample_end:
        hold.append("sample_expired")
    if cal_ok and sample_ok:
        if e.drift is None:
            pending.append("drift_missing")
        elif abs(e.drift) > 3:
            hold.append("drift_outside")
    else:
        pending.append("drift_not_evaluable")
    return "hold" if hold else "pending" if pending else "candidate", tuple(hold + pending)


def fixtures():
    r = Event()
    yield "in_window", r
    yield "cycle_edge", replace(r, tick=12, sample_end=15)
    yield "wrong_lookalike", replace(r, sample="A-edge", drift=0)
    yield "negative_drift_boundary", replace(r, drift=-3)
    yield "negative_drift_outside", replace(r, drift=-4)
    yield "sample_expiration", replace(r, tick=11)
    yield "missing_identity", replace(r, sample=None, drift=0)
    yield "missing_value", replace(r, drift=None)
    yield "repair_in_window", replace(r, changed_since_cal=True)
    yield "other_fixture", replace(r, cal_fixture="v1")


class Tests(unittest.TestCase):
    def test_half_open(self):
        self.assertEqual([classify(Event(tick=t, sample_end=20))[0]
                          for t in (-1,0,11,12)], ["hold","candidate","candidate","hold"])

    def test_drift_on_both_sides(self):
        self.assertEqual([classify(Event(drift=d))[0] for d in (-4,-3,3,4,None)],
                         ["hold","candidate","candidate","hold","pending"])

    def test_wrong_sample_drift_suppressed(self):
        self.assertEqual(classify(Event(sample="X", drift=400)),
                         ("hold",("wrong_sample","drift_not_evaluable")))
        self.assertEqual(classify(Event(sample=None, drift=0)),
                         ("pending",("identity_missing","drift_not_evaluable")))

    def test_joint_reasons(self):
        self.assertEqual(classify(Event(tick=12,sample="X", drift=0)),
                         ("hold",("cycle_invalid","wrong_sample","sample_expired",
                                  "drift_not_evaluable")))
        self.assertEqual(classify(Event(changed_since_cal=True))[0], "hold")

    def test_denominator(self):
        self.assertEqual(Counter(classify(r)[0] for _,r in fixtures()),
                         {"candidate":2,"hold":6,"pending":2})


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name,r in fixtures():
            print(name, *classify(r))
    else:
        raise SystemExit("usage: boundary_events.py [--test]")
