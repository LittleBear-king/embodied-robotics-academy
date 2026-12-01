"""Paper first-article checklist; does not inspect, assemble or release."""
from dataclasses import dataclass, replace
import unittest

SCOPES = ("appearance", "fit", "load", "material")


@dataclass(frozen=True)
class Note:
    subject: str
    revision: str
    scope: str
    verdict: str


def review(notes, subject, revision):
    out = dict.fromkeys(SCOPES, "unobserved")
    for n in notes:
        if n.scope not in SCOPES or n.verdict not in ("paper-match", "paper-mismatch"):
            raise ValueError("invalid paper witness")
        if n.subject != subject or n.revision != revision:
            continue
        if out[n.scope] != "unobserved":
            raise ValueError("unresolved duplicate witness")
        out[n.scope] = n.verdict
    return out


class Tests(unittest.TestCase):
    appearance = Note("duck-paper", "B", "appearance", "paper-match")
    fit = Note("duck-paper", "B", "fit", "paper-mismatch")

    def test_appearance_only(self):
        self.assertEqual(review([self.appearance], "duck-paper", "B"),
                         dict(zip(SCOPES, ("paper-match", "unobserved", "unobserved", "unobserved"))))

    def test_fit_mismatch_not_inferred_in_load(self):
        self.assertEqual(review([self.appearance, self.fit], "duck-paper", "B"),
                         dict(zip(SCOPES, ("paper-match", "paper-mismatch", "unobserved", "unobserved"))))

    def test_other_revision_and_subject(self):
        self.assertEqual(review([replace(self.appearance, revision="A"),
                                 replace(self.fit, subject="other")], "duck-paper", "B"),
                         dict.fromkeys(SCOPES, "unobserved"))

    def test_all_paper_match_no_release(self):
        all_notes = [replace(self.appearance, scope=s) for s in SCOPES]
        self.assertEqual(review(all_notes, "duck-paper", "B"), dict.fromkeys(SCOPES, "paper-match"))

    def test_unresolved_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            review([self.appearance, replace(self.appearance, verdict="paper-mismatch")],
                   "duck-paper", "B")


if __name__ == "__main__":
    unittest.main(verbosity=2)
