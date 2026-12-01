"""Fictional evidence lineage: not a certificate validator or product approval."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Identity:
    name: str
    variant: str
    revision: str
    configuration: str
    sample: str


@dataclass(frozen=True)
class Note:
    covered: Identity
    report_id: str
    ledger: str  # expected "classroom"


def review(old, proposed, report, ledger):
    if not report.report_id or report.ledger != ledger or report.covered != old:
        return "unresolved-reference", ()
    changed = tuple(k for k in ("variant", "revision", "configuration", "sample", "name")
                    if getattr(old, k) != getattr(proposed, k))
    if changed:
        return "paper-review-trigger", changed
    return "document-match-only", ()


OLD = Identity("paper-duck", "plain", "r1", "c1", "sample-1")
NOTE = Note(OLD, "note-1", "classroom")


class Tests(unittest.TestCase):
    def test_document_match_has_no_approval(self):
        self.assertEqual(review(OLD, OLD, NOTE, "classroom"), ("document-match-only", ()))

    def test_same_name_derivative_still_requires_review(self):
        modified = replace(OLD, variant="other", configuration="c2")
        self.assertEqual(review(OLD, modified, NOTE, "classroom"),
                         ("paper-review-trigger", ("variant", "configuration")))

    def test_same_variant_new_sample_is_not_identical(self):
        modified = replace(OLD, sample="sample-2")
        self.assertEqual(review(OLD, modified, NOTE, "classroom"),
                         ("paper-review-trigger", ("sample",)))

    def test_unresolved_report_prevents_confident_differences(self):
        for note in (replace(NOTE, covered=replace(OLD, revision="r0")),
                     replace(NOTE, ledger="planned"), replace(NOTE, report_id="")):
            self.assertEqual(review(OLD, replace(OLD, variant="other"), note, "classroom"),
                             ("unresolved-reference", ()))

    def test_revision_change_separate_from_name(self):
        self.assertEqual(review(OLD, replace(OLD, revision="r2"), NOTE, "classroom"),
                         ("paper-review-trigger", ("revision",)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
