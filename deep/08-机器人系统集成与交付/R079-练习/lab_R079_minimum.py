"""Defensive, entirely offline projection of fictional diagnostic cards."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Permission:
    subject: str
    purpose: str
    until: int
    read_only: bool


ENUMS = {"code": {"WAIT", "READY", "DEGRADED"}, "band": {"LOW", "MID", "HIGH"}}


def project(request, at, permit, card):
    if (request != "paper-read" or not permit.read_only or permit.purpose != "readiness"
            or not 0 <= at < permit.until or card.get("subject") != permit.subject):
        return "denied", {}
    for k, allowed in ENUMS.items():
        x = card.get(k)
        if type(x) is not str or x not in allowed:
            return "bad-input", {}
    return "paper-only", {k: card[k] for k in ENUMS}


class Tests(unittest.TestCase):
    def setUp(self):
        self.permit = Permission("toy-a", "readiness", 4, True)
        self.card = {"subject": "toy-a", "code": "WAIT", "band": "MID",
                     "note": "synthetic extra", "nested": {"note": "another synthetic extra"}}

    def test_exact_allowlist_and_no_mutation(self):
        self.assertEqual(project("paper-read", 3, self.permit, self.card),
                         ("paper-only", {"code": "WAIT", "band": "MID"}))
        self.assertIn("nested", self.card)

    def test_privilege_denied_even_when_valid_fields(self):
        self.assertEqual(project("paper-write", 3, self.permit, self.card), ("denied", {}))
        wrong_purpose = Permission("toy-a", "inventory", 4, True)
        self.assertEqual(project("paper-read", 3, wrong_purpose, self.card), ("denied", {}))

    def test_subject_and_expiry(self):
        for tick in [-1, 4, 5]:
            self.assertEqual(project("paper-read", tick, self.permit, self.card), ("denied", {}))
        foreign = dict(self.card, subject="toy-b")
        self.assertEqual(project("paper-read", 3, self.permit, foreign), ("denied", {}))

    def test_allowed_field_is_not_arbitrary_text(self):
        for data in ["FREE_TEXT", {"synthetic": "extra"}, None]:
            altered = dict(self.card, code=data)
            self.assertEqual(project("paper-read", 3, self.permit, altered), ("bad-input", {}))

    def test_failure_never_returns_raw_card(self):
        for req in ["paper-write", "other"]:
            self.assertEqual(project(req, 1, self.permit, self.card)[1], {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
