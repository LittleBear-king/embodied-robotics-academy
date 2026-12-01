from unittest import TestCase
from freshness import Packet, Replay


class ReplayTest(TestCase):
    def setUp(self):
        self.r = Replay('A')

    def accept(self, n, now=None, *, value=7, movement=None):
        return self.r.report(n*10+5 if now is None else now, Packet(n, n*10, value),
                             session='A', witness_moved=movement)

    def test_boundary_inclusive_but_one_later_is_stale(self):
        self.assertEqual(self.accept(0, now=30), 'waiting_for_consistency')
        self.assertEqual(self.accept(1, now=41), 'stale_arrival')
        self.assertEqual(self.r.stamp, 0)

    def test_stationary_count_not_fault_without_external_movement(self):
        self.assertEqual([self.accept(i) for i in range(4)],
                         ['waiting_for_consistency']*2 + ['paper_stream_consistent']*2)

    def test_fresh_but_frozen_is_not_timeout(self):
        self.accept(0)
        self.assertEqual(self.accept(1, movement=True), 'waiting_for_consistency')
        self.assertEqual(self.accept(2, movement=True), 'paper_stream_consistent')
        self.assertEqual(self.accept(3, movement=True), 'suspected_frozen_count')
        self.assertEqual(self.accept(4, movement=None), 'suspected_frozen_count')
        self.assertEqual(self.accept(5, value=8, movement=True), 'waiting_for_consistency')

    def test_invalid_packet_never_refreshes_accepted_stamp(self):
        self.accept(0)
        self.assertEqual(self.r.report(20, Packet(1, 18, 0, False), session='A'), 'bad_packet')
        self.assertEqual(self.r.report(31, session='A'), 'no_recent_packet')

    def test_gap_resync_does_not_imply_recovery(self):
        self.accept(0)
        self.assertEqual(self.accept(2), 'sequence_gap')
        self.assertEqual(self.accept(3), 'waiting_for_consistency')
        self.assertEqual(self.accept(4), 'waiting_for_consistency')
        self.assertEqual(self.accept(5), 'paper_stream_consistent')

    def test_duplicate_wrong_session_future_and_reversed_evaluation_clock(self):
        self.accept(0)
        self.assertEqual(self.r.report(6, Packet(0, 0, 7), session='A'), 'duplicate_or_reordered')
        self.assertEqual(self.r.report(7, Packet(1, 6, 8), session='B'), 'wrong_session')
        self.assertEqual(self.r.report(8, Packet(1, 11, 8), session='A'), 'future_timestamp')
        self.assertEqual(self.r.report(7, session='A'), 'clock_reversal')
