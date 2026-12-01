from dataclasses import replace
from unittest import TestCase
from paper_link import FIRST, Ledger


class PaperLedgerTest(TestCase):
    def setUp(self):
        self.l = Ledger("A")

    def test_ack_loss_retry_does_not_reapply(self):
        self.assertEqual(self.l.receive(3, FIRST), "recorded_on_paper")
        self.assertEqual(self.l.receive(4, FIRST), "already_recorded")
        self.assertEqual(self.l.commits, 1)

    def test_expiry_and_future_closed_interval(self):
        self.assertEqual(self.l.receive(1, FIRST), "invalid_or_expired")
        self.assertEqual(self.l.receive(5, FIRST), "recorded_on_paper")
        self.assertEqual(self.l.receive(6, FIRST), "invalid_or_expired")
        self.assertEqual(self.l.commits, 1)

    def test_reused_identity_not_same_payload(self):
        self.l.receive(3, FIRST)
        self.assertEqual(self.l.receive(4, replace(FIRST, value=8)), "identity_conflict")
        self.assertEqual(self.l.commits, 1)

    def test_other_session_or_older_revision_refused(self):
        self.assertEqual(self.l.receive(3, replace(FIRST, session="old")), "session_mismatch")
        self.l.receive(3, replace(FIRST, request_id="q2", revision=2))
        self.assertEqual(self.l.receive(4, FIRST), "obsolete_revision")

    def test_acknowledgement_does_not_prove_readback(self):
        self.assertEqual(self.l.receive(3, FIRST), "recorded_on_paper")
        self.assertEqual(self.l.readback("q1", 7, session="A", fresh=False), "readback_unqualified")
        self.assertEqual(self.l.readback("q1", 8, session="A", fresh=True), "paper_readback_mismatch")
        self.assertEqual(self.l.readback("q1", 7, session="A", fresh=True), "paper_readback_matches")

    def test_newer_revision_prevents_old_ack_being_current_readback(self):
        self.l.receive(3, FIRST)
        self.l.receive(4, replace(FIRST, request_id="q2", revision=2))
        self.assertEqual(self.l.readback("q1", 7, session="A", fresh=True), "readback_superseded")
