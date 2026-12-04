from dataclasses import replace
from itertools import product
import unittest

from handoff import Case, Permit, draft

CASE = Case("fake-internal", 2, "robot-family-a", "response", "reported",
            ("fake-name", "fake-private-notes", "fake-precise-serial"))
LAB = Permit("fake-internal", 2, "repair-lab", "fault-review", 1, 5)
QA = Permit("fake-internal", 2, "quality-team", "trend-code-review", 1, 5)


class HandoffTests(unittest.TestCase):
    def test_recipient_mapped_to_minimum_fields(self):
        self.assertEqual(draft(CASE, LAB, "repair-lab", "fault-review", 1),
                         ("candidate", (("family", "robot-family-a"), ("symptom", "response"),
                                        ("evidence", "reported"))))
        self.assertEqual(draft(CASE, QA, "quality-team", "trend-code-review", 4),
                         ("candidate", (("symptom", "response"), ("evidence", "reported"))))

    def test_private_fields_are_not_relayed(self):
        ref = draft(CASE, LAB, "repair-lab", "fault-review", 2)
        changed = replace(CASE, private=("another-private-text",))
        self.assertEqual(draft(changed, LAB, "repair-lab", "fault-review", 2), ref)
        for secret in (CASE.internal, *CASE.private, *changed.private):
            self.assertNotIn(secret, repr(ref))

    def test_block_old_version_and_scope(self):
        for permit, who, why, tick in [
            (None, "repair-lab", "fault-review", 2),
            (LAB, "repair-lab", "fault-review", 5),
            (LAB, "repair-lab", "fault-review", 0),
            (replace(LAB, revision=1), "repair-lab", "fault-review", 2),
            (replace(LAB, internal="other"), "repair-lab", "fault-review", 2),
            (LAB, "quality-team", "fault-review", 2),
            (LAB, "repair-lab", "trend-code-review", 2),
        ]:
            with self.subTest(permit=permit, who=who, why=why, tick=tick):
                self.assertEqual(draft(CASE, permit, who, why, tick), ("blocked", ()))

    def test_reject_free_text_and_bad_time_shapes(self):
        for case, permit, tick in [
            (replace(CASE, symptom="description-fake-address"), LAB, 2),
            (replace(CASE, family="device-fake-serial"), LAB, 2),
            (replace(CASE, evidence="verified on raw trace"), LAB, 2),
            (CASE, replace(LAB, end=1), 2),
            (CASE, replace(LAB, revision=True), 2),
            (CASE, LAB, True),
        ]:
            with self.subTest(case=case, permit=permit, tick=tick):
                with self.assertRaisesRegex(ValueError, "^invalid synthetic handoff input$"):
                    draft(case, permit, "repair-lab", "fault-review", tick)

    def test_independent_grid(self):
        privileged = {("repair-lab", "fault-review"), ("quality-team", "trend-code-review")}
        count = 0
        for who, why, tick, rev, anchor in product(
                ("repair-lab", "quality-team", "public"),
                ("fault-review", "trend-code-review", "inventory"), range(6), (1, 2),
                ("fake-internal", "another")):
            permit = Permit(anchor, rev, who, why, 1, 5)
            result = draft(CASE, permit, who, why, tick)
            allowed = ((who, why) in privileged and tick in (1, 2, 3, 4)
                       and (rev, anchor) == (2, CASE.internal))
            self.assertEqual(result[0], "candidate" if allowed else "blocked")
            if not allowed:
                self.assertEqual(result[1], ())
            count += 1
        self.assertEqual(count, 216)


if __name__ == "__main__":
    unittest.main(verbosity=2)
