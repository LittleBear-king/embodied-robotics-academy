"""Synthetic classroom observations only; no approvals, fixtures, files or I/O."""
from dataclasses import dataclass, replace
import sys
import unittest

TARGET = "training-reference-R3"
FIXTURE = "mock-reader-X2"
OBSERVATION = 20
BASELINE_GROUP = "frozen-reference-team"
BASELINE_ACQUISITION = "witness-M-one"


@dataclass(frozen=True)
class Evidence:
    sample: str | None = TARGET
    session: str | None = "training-session-8"
    specimen_state: str | None = "eligible"
    fixture: str | None = FIXTURE
    expected: int | None = OBSERVATION
    observed: int | None = OBSERVATION
    expected_source: str | None = BASELINE_GROUP
    actual_source: str | None = "separate-observation-team"
    expected_acquisition: str | None = BASELINE_ACQUISITION
    actual_acquisition: str | None = "practice-session-N"


def audit(e: Evidence):
    definite = []
    missing = [name for name, value in vars(e).items() if value is None]
    for key, expected in (("sample", TARGET), ("session", "training-session-8"),
                          ("specimen_state", "eligible"), ("fixture", FIXTURE),
                          ("expected", OBSERVATION), ("observed", OBSERVATION),
                          ("expected_source", BASELINE_GROUP),
                          ("expected_acquisition", BASELINE_ACQUISITION)):
        actual = getattr(e, key)
        if actual is not None and actual != expected:
            definite.append(key)
    if definite:
        return "training_block", tuple(definite + ["missing:" + k for k in missing])
    if missing:
        return "training_pending", tuple(missing)
    if e.actual_source == e.expected_source or e.actual_acquisition == e.expected_acquisition:
        return "training_pending", ("non_independent_observation",)
    return "training_match_not_certified", ()


class Test(unittest.TestCase):
    def test_match_is_not_certification(self):
        self.assertEqual(audit(Evidence()), ("training_match_not_certified", ()))

    def test_reference_known_damaged_even_if_value_matches(self):
        self.assertEqual(audit(replace(Evidence(), specimen_state="damaged")),
                         ("training_block", ("specimen_state",)))

    def test_wrong_revision_and_session_cannot_hide_behind_match(self):
        self.assertEqual(audit(replace(Evidence(), sample="training-reference-R2", session="training-session-3")),
                         ("training_block", ("sample", "session")))

    def test_renamed_output_same_acquisition_not_independent(self):
        self.assertEqual(audit(replace(Evidence(), actual_source="other-filename", actual_acquisition=BASELINE_ACQUISITION)),
                         ("training_pending", ("non_independent_observation",)))

    def test_deliberate_defect_detected_not_confused_with_missing(self):
        self.assertEqual(audit(replace(Evidence(), observed=24)), ("training_block", ("observed",)))
        self.assertEqual(audit(replace(Evidence(), observed=None)), ("training_pending", ("observed",)))
        self.assertEqual(audit(replace(Evidence(), specimen_state="damaged", observed=None)),
                         ("training_block", ("specimen_state", "missing:observed")))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for title, example in {
            "match": Evidence(),
            "damaged": replace(Evidence(), specimen_state="damaged"),
            "wrong-revision": replace(Evidence(), sample="training-reference-R2"),
            "shared-acquisition": replace(Evidence(), actual_acquisition=BASELINE_ACQUISITION),
            "deliberate-defect": replace(Evidence(), observed=24),
        }.items():
            print(title, audit(example))
