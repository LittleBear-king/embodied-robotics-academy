"""Offline symbolic pipeline only; never opens connections or invokes actions."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Request:
    label: str
    issued: int


@dataclass(frozen=True)
class Feedback:
    label: str
    at: int


LABELS = {"paper-a", "paper-b"}


def classify(req, now, feedback):
    # Output: candidate for display only, observed label, restrained audit code.
    if req.label not in LABELS or not 0 <= req.issued <= now:
        return None, None, "bad-request"
    if now - req.issued > 2:
        return None, None, "stale-request"
    if (feedback is None or feedback.label not in LABELS
            or not 0 <= feedback.at <= now or now-feedback.at > 1):
        return None, None, "unknown-feedback"
    if req.label != feedback.label:
        return req.label, feedback.label, "paper-disagreement"
    return req.label, feedback.label, "paper-match"


class Tests(unittest.TestCase):
    def test_distinct_candidate_and_feedback(self):
        self.assertEqual(classify(Request("paper-a", 1), 2, Feedback("paper-b", 2)),
                         ("paper-a", "paper-b", "paper-disagreement"))

    def test_future_or_bad_request_not_projected(self):
        for req in [Request("paper-a", 3), Request("long fictional note", 1)]:
            self.assertEqual(classify(req, 2, Feedback("paper-a", 2)),
                             (None, None, "bad-request"))

    def test_expired_request_and_edge(self):
        f = Feedback("paper-a", 4)
        self.assertEqual(classify(Request("paper-a", 1), 4, f), (None, None, "stale-request"))
        self.assertEqual(classify(Request("paper-a", 2), 4, f), ("paper-a", "paper-a", "paper-match"))

    def test_feedback_missing_or_stale_or_future(self):
        for f in [None, Feedback("paper-a", 0), Feedback("paper-a", 4), Feedback("other note", 3)]:
            self.assertEqual(classify(Request("paper-a", 2), 3, f),
                             (None, None, "unknown-feedback"))

    def test_expected_values_not_sent_to_audit(self):
        codes = [classify(Request(v, 0), 1, Feedback(v, 0))[2] for v in LABELS]
        self.assertEqual(codes, ["paper-match", "paper-match"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
