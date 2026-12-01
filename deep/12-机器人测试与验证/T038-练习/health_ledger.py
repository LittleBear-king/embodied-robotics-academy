"""Paper health records; no real clocks, devices, services or monitoring."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Stamp:
    domain: str
    epoch: str
    tick: int


@dataclass(frozen=True)
class Evidence:
    frame: int
    reference_seen: bool
    fixture: Stamp | None
    target: Stamp | None
    expected: int
    observed: int | None
    version: str = "synthetic-1"


def check(stamp, domain, epoch):
    return (isinstance(stamp, Stamp) and stamp.domain == domain and stamp.epoch == epoch
            and type(stamp.tick) is int and stamp.tick >= 0)


def audit(rows):
    outcomes = []
    highest_fixture = highest_target = -1
    for frame, row in enumerate(rows):
        if frame != row.frame or row.version != "synthetic-1" or not row.reference_seen:
            state = "observation-gap"
        elif not check(row.fixture, "fixture", "F-A"):
            state = "fixture-no-evidence"
        elif row.fixture.tick <= highest_fixture:
            state = "fixture-no-progress"
        else:
            highest_fixture = row.fixture.tick
            if not check(row.target, "target", "T-A"):
                state = "target-no-evidence"
            elif row.target.tick <= highest_target:
                state = "target-no-progress"
            else:
                highest_target = row.target.tick
                if row.observed is None:
                    state = "comparison-missing"
                elif row.expected != row.observed:
                    state = "algorithm-disagreement"
                else:
                    state = "paper-agreement"
        outcomes.append(state)
    return tuple(outcomes)


def nominal():
    return tuple(Evidence(i, True, Stamp("fixture", "F-A", 100+3*i),
                          Stamp("target", "T-A", 900+i), i*i, i*i)
                 for i in range(4))


def variant(**changes):
    rows = nominal()
    return rows[:2]+(replace(rows[2], **changes),)+rows[3:]


class Checks(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(audit(nominal()), ("paper-agreement",)*4)

    def test_fixture_gap_does_not_blame_target(self):
        self.assertEqual(audit(variant(fixture=None, observed=999))[2], "fixture-no-evidence")
        self.assertEqual(audit(variant(fixture=nominal()[1].fixture, observed=999))[2],
                         "fixture-no-progress")

    def test_target_missing_does_not_claim_algorithm_error(self):
        self.assertEqual(audit(variant(target=None, observed=999))[2], "target-no-evidence")
        self.assertEqual(audit(variant(target=nominal()[1].target, observed=999))[2],
                         "target-no-progress")

    def test_healthy_comparison_disagreement_is_distinct(self):
        self.assertEqual(audit(variant(observed=999))[2], "algorithm-disagreement")
        self.assertEqual(audit(variant(observed=None))[2], "comparison-missing")

    def test_session_mismatch_and_reference_failure(self):
        self.assertEqual(audit(variant(fixture=Stamp("fixture", "F-B", 106)))[2],
                         "fixture-no-evidence")
        self.assertEqual(audit(variant(target=Stamp("fixture", "F-A", 902)))[2],
                         "target-no-evidence")
        self.assertEqual(audit(variant(reference_seen=False, observed=999))[2],
                         "observation-gap")

    def test_offset_and_scale_preserve_domain_local_progress(self):
        rows = tuple(replace(r, fixture=replace(r.fixture,tick=2*r.fixture.tick+500),
                             target=replace(r.target,tick=3*r.target.tick+1700))
                     for r in nominal())
        self.assertEqual(audit(rows), audit(nominal()))
        self.assertEqual(audit(variant(version="unrecognized"))[2], "observation-gap")


def demo():
    print("SYNTHETIC OBSERVATION ONLY")
    for name, v in (("clean", nominal()), ("fixture-gap", variant(fixture=None, observed=999)),
                    ("target-gap", variant(target=None, observed=999)),
                    ("disagreement", variant(observed=999)),
                    ("reference-gap", variant(reference_seen=False, observed=999))):
        print(name, audit(v))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
