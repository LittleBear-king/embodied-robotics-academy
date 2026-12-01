"""Synthetic publication-audit cards. No files, network, or publishing."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Card:
    name: str
    origin: str
    rights: str
    audience: str
    claim: str
    review_revision: str
    embedded: tuple[str, ...] = ()


SAMPLE = Card("method-only", "new-synthetic", "paper-reviewed",
              "teaching-public-example", "offline-synthetic-only", "example-r1")


def reasons(card, review_revision):
    failures = []
    if card.origin != "new-synthetic":
        failures.append("non-synthetic-or-unverified-origin")
    if card.rights != "paper-reviewed":
        failures.append("rights-review-missing")
    if card.audience != "teaching-public-example":
        failures.append("outside-review-audience")
    if card.claim != "offline-synthetic-only":
        failures.append("claim-exceeds-evidence")
    if card.review_revision != review_revision:
        failures.append("stale-review")
    if card.embedded:
        failures.append("embedded-material-needs-independent-review")
    return "PAPER_ONLY_NOT_PUBLISHED", tuple(failures)


class Tests(unittest.TestCase):
    def test_clean_demo_has_no_release_path(self):
        self.assertEqual(reasons(SAMPLE, "example-r1"), ("PAPER_ONLY_NOT_PUBLISHED", ()))

    def test_renaming_does_not_change_provenance(self):
        c = replace(SAMPLE, name="anonymous", origin="supplied-third-party")
        self.assertIn("non-synthetic-or-unverified-origin", reasons(c, "example-r1")[1])

    def test_offline_does_not_support_physical_claim(self):
        c = replace(SAMPLE, claim="hardware-verified")
        self.assertIn("claim-exceeds-evidence", reasons(c, "example-r1")[1])

    def test_permissions_do_not_carry_across_audiences_and_versions(self):
        c = replace(SAMPLE, audience="private-team", review_revision="example-r0")
        self.assertEqual(reasons(c, "example-r1")[1],
                         ("outside-review-audience", "stale-review"))

    def test_clean_parent_does_not_cover_embedded_asset(self):
        c = replace(SAMPLE, embedded=("supplier-mesh",))
        self.assertEqual(reasons(c, "example-r1")[1], ("embedded-material-needs-independent-review",))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(reasons(SAMPLE, "example-r1"))
        print(reasons(replace(SAMPLE, embedded=("vendor-part",), claim="built"), "example-r1"))
    else:
        unittest.main()
