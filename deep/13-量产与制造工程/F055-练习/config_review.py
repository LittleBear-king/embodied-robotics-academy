"""Synthetic, offline evidence classification. Never authorizes actual release."""
from dataclasses import dataclass, replace
import hashlib
import unittest
import sys

CONFIG = b"synthetic-classroom:profile-A:rev-3"
IDENTITY = hashlib.sha256(CONFIG).hexdigest()
# Approved training tuple is pinned separately from the candidate's claims.
BASELINE = ("fw-training-3", "board-training-B", "duck-class-A", IDENTITY)
SCOPE = ("offline-record-review", "training-only")


@dataclass(frozen=True)
class Candidate:
    build: str | None = BASELINE[0]
    board: str | None = BASELINE[1]
    profile: str | None = BASELINE[2]
    claimed_digest: str | None = IDENTITY
    config: bytes | None = CONFIG
    reported_digest: str | None = IDENTITY
    report_source: str | None = "synthetic-independent-report"
    scope: tuple[str, str] | None = SCOPE


def review(c: Candidate) -> tuple[str, tuple[str, ...]]:
    missing = [name for name, value in vars(c).items() if value is None]
    contradictions = []
    for name, expected in zip(("build", "board", "profile", "claimed_digest"), BASELINE):
        seen = getattr(c, name)
        if seen is not None and seen != expected:
            contradictions.append(name)
    if c.config is not None and hashlib.sha256(c.config).hexdigest() != BASELINE[3]:
        contradictions.append("config_bytes")
    if c.reported_digest is not None and c.reported_digest != BASELINE[3]:
        contradictions.append("reported_digest")
    if c.scope is not None and c.scope != SCOPE:
        contradictions.append("scope")
    if contradictions:
        return "training_block", tuple(contradictions + ["missing:" + x for x in missing])
    if missing:
        return "training_pending", tuple(missing)
    if c.report_source != "synthetic-independent-report":
        return "training_pending", ("report_not_independent",)
    return "training_match_not_authorized", ()


class Test(unittest.TestCase):
    def test_valid_material_not_permission(self):
        self.assertEqual(review(Candidate()), ("training_match_not_authorized", ()))

    def test_same_name_edit_and_fake_claim(self):
        bad = replace(Candidate(), config=CONFIG + b"\n")
        self.assertEqual(review(bad), ("training_block", ("config_bytes",)))

    def test_other_correctly_hashed_profile_is_still_wrong(self):
        change = b"synthetic-classroom:profile-B:rev-3"
        new = hashlib.sha256(change).hexdigest()
        bad = replace(Candidate(), config=change, claimed_digest=new, reported_digest=new)
        self.assertEqual(review(bad), ("training_block", ("claimed_digest", "config_bytes", "reported_digest")))

    def test_missing_and_disagreement_are_distinct(self):
        self.assertEqual(review(replace(Candidate(), reported_digest=None)), ("training_pending", ("reported_digest",)))
        bad = replace(Candidate(), board="other-board", reported_digest=None)
        self.assertEqual(review(bad), ("training_block", ("board", "missing:reported_digest")))

    def test_shared_source_and_out_of_scope(self):
        self.assertEqual(review(replace(Candidate(), report_source="same-candidate-manifest")),
                         ("training_pending", ("report_not_independent",)))
        self.assertEqual(review(replace(Candidate(), scope=("actuator-command", "training-only"))),
                         ("training_block", ("scope",)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for title, example in {
            "matching": Candidate(),
            "wrong-board": replace(Candidate(), board="other-board"),
            "changed-bytes": replace(Candidate(), config=CONFIG + b"\n"),
            "missing-independent-report": replace(Candidate(), report_source=None),
        }.items():
            print(title, review(example))
