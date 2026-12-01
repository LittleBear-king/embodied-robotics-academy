#!/usr/bin/env python3
"""In-memory contract replay. Profiles A/B are invented, not DDS implementations."""
from dataclasses import dataclass, replace
from typing import NamedTuple
import unittest

MAX_AGE_MS = 10
EXPECTED_TYPE = "DuckIntent/v1"


@dataclass(frozen=True)
class Profile:
    readiness_ms: int
    normal_delay_ms: int
    late_join_retains: bool


A = Profile(2, 2, True)
B = Profile(6, 4, False)


@dataclass(frozen=True)
class Intent:
    epoch: int
    sequence: int
    source_ms: int
    type_id: str = EXPECTED_TYPE


class Delivery(NamedTuple):
    received_ms: int
    intent: Intent


SCHEDULE = (Intent(1, 0, 3), Intent(1, 1, 7), Intent(1, 2, 11))
DEADLINE_WORK = (Intent(1, 5, 20),)


def schedule(profile, samples):
    """Training assumption: one cached sample, no transport or middleware."""
    pending = None
    result = []
    for msg in samples:
        if msg.source_ms < profile.readiness_ms:
            pending = msg
        else:
            result.append(Delivery(msg.source_ms + profile.normal_delay_ms, msg))
    if profile.late_join_retains and pending is not None:
        result.append(Delivery(profile.readiness_ms + profile.normal_delay_ms, pending))
    return sorted(result, key=lambda event: event.received_ms)


class Gate:
    def __init__(self, epoch=1):
        self.epoch = epoch
        self.last = -1

    def receive(self, event):
        at, msg = event
        if msg.type_id != EXPECTED_TYPE:
            return "bad-type"
        if msg.epoch != self.epoch:
            return "bad-epoch"
        age = at - msg.source_ms
        if age < 0 or age > MAX_AGE_MS:
            return "bad-age"
        if msg.sequence <= self.last:
            return "not-new"
        self.last = msg.sequence
        return "accepted"


def review(events, required):
    gate = Gate()
    accepted = {}
    for event in events:
        if gate.receive(event) == "accepted":
            accepted[event.intent.sequence] = event.received_ms - event.intent.source_ms
    return [
        (seq, "missing" if seq not in accepted
         else "in-time" if accepted[seq] <= deadline else "late")
        for seq, deadline in required
    ]


class ContractChecks(unittest.TestCase):
    def test_same_gate_accepts_live_semantics_on_both_profiles(self):
        required = [(1, 5), (2, 5)]
        for profile in (A, B):
            self.assertEqual(review(schedule(profile, SCHEDULE), required),
                             [(1, "in-time"), (2, "in-time")])

    def test_required_early_sample_and_late_join_replay(self):
        self.assertEqual(review(schedule(A, SCHEDULE), [(0, 5)]), [(0, "in-time")])
        self.assertEqual(review(schedule(B, SCHEDULE), [(0, 5)]), [(0, "missing")])
        for profile in (A, B):
            preserved = replace(profile, readiness_ms=6, late_join_retains=True)
            self.assertIn(0, [e.intent.sequence for e in schedule(preserved, SCHEDULE)])
            gone = replace(preserved, late_join_retains=False)
            self.assertNotIn(0, [e.intent.sequence for e in schedule(gone, SCHEDULE)])
        late_retained = replace(B, late_join_retains=True)
        self.assertEqual(review(schedule(late_retained, SCHEDULE), [(0, 5)]), [(0, "late")])

    def test_candidate_latency_gate_is_stricter_than_application_freshness(self):
        self.assertEqual(review(schedule(A, DEADLINE_WORK), [(5,3)]), [(5,"in-time")])
        self.assertEqual(review(schedule(B, DEADLINE_WORK), [(5,3)]), [(5,"late")])

    def test_gate_negative_fixtures_keep_highwater_safe(self):
        for profile in (A, B):
            gate = Gate()
            seq7 = Intent(1,7,20)
            self.assertEqual(gate.receive(schedule(profile,[seq7])[0]),"accepted")
            self.assertEqual(gate.receive(Delivery(24,seq7)),"not-new")
            self.assertEqual(gate.receive(Delivery(24,Intent(1,6,21))),"not-new")
            self.assertEqual(gate.receive(Delivery(25,Intent(2,100,24))),"bad-epoch")
            self.assertEqual(gate.receive(Delivery(28,Intent(1,100,27,"DuckIntent/v2"))),"bad-type")
            self.assertEqual(gate.receive(Delivery(35,Intent(1,100,24))),"bad-age")
            self.assertEqual(gate.receive(Delivery(36,Intent(1,100,37))),"bad-age")
            self.assertEqual(gate.receive(Delivery(38,Intent(1,8,28))),"accepted")
            self.assertEqual(gate.last,8)

    def test_explicit_new_session_resets_order_not_global_time(self):
        epoch2 = Gate(epoch=2)
        self.assertEqual(epoch2.receive(Delivery(103,Intent(1,1000,101))),"bad-epoch")
        self.assertEqual(epoch2.receive(Delivery(104,Intent(2,0,102))),"accepted")

    def test_missing_is_not_late_and_samples_differ_between_profiles(self):
        self.assertEqual(review([],[(0,3)]),[(0,"missing")])
        self.assertEqual([e.received_ms for e in schedule(A,SCHEDULE)],[5,9,13])
        self.assertEqual([e.received_ms for e in schedule(B,SCHEDULE)],[11,15])


if __name__ == "__main__":
    unittest.main(verbosity=2)
