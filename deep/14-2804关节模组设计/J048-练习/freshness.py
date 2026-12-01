"""Fictional replay health labels only. Does not control a system."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Packet:
    sequence: int
    stamp_ms: int
    count: int
    valid_integrity: bool = True


class Replay:
    def __init__(self, session):
        if not session:
            raise ValueError('replay session required')
        self.session = session
        self.sequence = None
        self.stamp = None
        self.last_seen = None
        self.count = None
        self.clean = 0
        self.in_health = False
        self.static_while_witness_moves = 0
        self.suspected_frozen = False

    def _fault(self, code):
        self.clean = 0
        self.in_health = False
        self.static_while_witness_moves = 0
        return code

    def report(self, now_ms, packet=None, *, session, witness_moved=None):
        # Toy times are on the same clock and already expressed as integers.
        if self.last_seen is not None and now_ms < self.last_seen:
            return self._fault('clock_reversal')
        self.last_seen = now_ms
        if session != self.session:
            return self._fault('wrong_session')
        if packet is None:
            if self.stamp is None or now_ms - self.stamp > 30:
                return self._fault('no_recent_packet')
            return 'no_new_packet'
        if not packet.valid_integrity or not 0 <= packet.count < 4096 or packet.sequence < 0:
            return self._fault('bad_packet')
        age = now_ms - packet.stamp_ms
        if age < 0:
            return self._fault('future_timestamp')
        if age > 30:
            return self._fault('stale_arrival')
        if self.sequence is not None and (packet.sequence <= self.sequence or packet.stamp_ms <= self.stamp):
            return self._fault('duplicate_or_reordered')
        skipped = self.sequence is not None and packet.sequence != self.sequence + 1
        unchanged = self.count is not None and self.count == packet.count
        self.sequence, self.stamp, self.count = packet.sequence, packet.stamp_ms, packet.count
        if skipped:
            return self._fault('sequence_gap')
        self.static_while_witness_moves = (
            self.static_while_witness_moves + 1 if unchanged and witness_moved is True else 0)
        if self.static_while_witness_moves >= 3:
            self.suspected_frozen = True
        if self.suspected_frozen and not unchanged and witness_moved is True:
            self.suspected_frozen = False
        if self.suspected_frozen:
            self.clean = 0
            self.in_health = False
            return 'suspected_frozen_count'
        self.clean += 1
        self.in_health = self.clean >= 3
        return 'paper_stream_consistent' if self.in_health else 'waiting_for_consistency'


if __name__ == '__main__':
    r = Replay('A')
    for now, packet, moves in [
        (5, Packet(0, 0, 10), None), (15, Packet(1, 10, 10), None),
        (25, Packet(2, 20, 10), None), (35, Packet(3, 30, 10), True),
        (45, Packet(4, 40, 10), True), (55, Packet(5, 50, 10), True),
        (100, Packet(6, 60, 11), None), (105, None, None),
        (115, Packet(6, 110, 11), True), (125, Packet(7, 120, 12), None),
        (135, Packet(8, 130, 13), None),
    ]:
        print(now, r.report(now, packet, session='A', witness_moved=moves))
