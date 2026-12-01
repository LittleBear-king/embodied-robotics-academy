"""Static classroom review of a synthetic recovery record. Never authorizes action."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Mark:
    incident: str
    kind: str
    tick: int
    value: str


CASE = (
    Mark("case-A", "status", 2, "unknown"),
    Mark("case-A", "status", 4, "failed"),
    Mark("case-A", "termination-record", 5, "present"),
    Mark("case-A", "cause-evidence", 6, "present"),
    Mark("case-A", "recheck-evidence", 7, "present"),
)


def review(records, incident, request_tick, due_tick):
    if request_tick < 0 or due_tick < 0:
        raise ValueError("invalid paper timeline")
    visible = tuple(x for x in records if x.incident == incident and x.tick <= request_tick)
    status = tuple(x for x in visible if x.kind == "status")
    failed = any(x.value == "failed" for x in status)
    uncertain = not status or any(x.value != "failed" for x in status)
    reason = []
    if failed:
        reason.append("detected-failure")
    if uncertain:
        reason.append("unknown-observation")
    failure_tick = max((x.tick for x in status if x.value == "failed"), default=-1)
    ordered = failure_tick >= 0
    prior = failure_tick
    for kind in ("termination-record", "cause-evidence", "recheck-evidence"):
        times = [x.tick for x in visible
                 if x.kind == kind and x.value == "present" and x.tick > prior]
        if not times or not ordered:
            reason.append(f"incomplete:{kind}")
            ordered = False
        else:
            prior = min(times)
    if request_tick > due_tick:
        reason.append("review-budget-missed")
    return "PAPER_ONLY_NO_RECOVERY", tuple(reason), ordered and request_tick <= due_tick


class Tests(unittest.TestCase):
    def test_unknown_is_not_confirmed_failure(self):
        code, reasons, complete = review(CASE, "case-A", 2, 8)
        self.assertEqual(code, "PAPER_ONLY_NO_RECOVERY")
        self.assertIn("unknown-observation", reasons)
        self.assertNotIn("detected-failure", reasons)
        self.assertFalse(complete)

    def test_detected_failure_and_unknown_both_preserved(self):
        _, reasons, complete = review(CASE, "case-A", 4, 8)
        self.assertEqual(reasons[:2], ("detected-failure", "unknown-observation"))
        self.assertFalse(complete)

    def test_early_request_cannot_borrow_future_recheck(self):
        _, reasons, complete = review(CASE, "case-A", 6, 8)
        self.assertEqual(reasons[-1], "incomplete:recheck-evidence")
        self.assertFalse(complete)

    def test_completed_check_does_not_grant_recovery(self):
        self.assertEqual(review(CASE, "case-A", 7, 8),
                         ("PAPER_ONLY_NO_RECOVERY",
                          ("detected-failure", "unknown-observation"), True))
        result = review(CASE, "case-A", 9, 8)
        self.assertIn("review-budget-missed", result[1])
        self.assertFalse(result[2])

    def test_out_of_sequence_and_wrong_incident(self):
        mixed = CASE[:-1]+(replace(CASE[-1], incident="case-B"),)
        reordered = CASE[:-1]+(replace(CASE[-1], tick=5),)
        duplicate_failure = CASE+(Mark("case-A", "status", 8, "failed"),)
        for records in (mixed, reordered, duplicate_failure):
            self.assertIn("incomplete:recheck-evidence",
                          review(records, "case-A", 8, 8)[1])
            self.assertFalse(review(records, "case-A", 8, 8)[2])


if __name__ == "__main__":
    if "--demo" in sys.argv:
        for t in (2, 4, 6, 7, 9):
            print(t, review(CASE, "case-A", t, 8))
    else:
        unittest.main()
