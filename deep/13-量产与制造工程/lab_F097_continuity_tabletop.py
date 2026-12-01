from dataclasses import dataclass


@dataclass(frozen=True)
class Packet:
    alarms: frozenset
    touched: frozenset
    isolated: frozenset
    rollback_applied: bool
    rollback_verified: bool
    known_baseline: bool
    count_reconciled: bool
    incoming_ack: bool


def gate(p):
    stopped = bool(p.alarms)
    contained = stopped and bool(p.touched) and p.touched <= p.isolated
    rollback_ready = contained and p.rollback_applied and p.rollback_verified and p.known_baseline
    review_ready = rollback_ready and p.count_reconciled and p.incoming_ack
    return stopped, contained, rollback_ready, review_ready


BASE = dict(alarms=frozenset({"fixture_offset"}), touched=frozenset({"u1","u2"}),
            isolated=frozenset({"u1","u2"}), rollback_applied=True,
            rollback_verified=True, known_baseline=True, count_reconciled=True, incoming_ack=True)


def probe(**change):
    return gate(Packet(**(BASE | change)))


def main():
    assert probe(alarms=frozenset()) == (False, False, False, False)
    assert probe(isolated=frozenset({"u1"})) == (True, False, False, False)
    print("PASS stop is independent from incomplete containment")
    assert probe(rollback_verified=False) == (True, True, False, False)
    assert probe(known_baseline=False) == (True, True, False, False)
    print("PASS action alone is not independently verified rollback")
    assert probe(incoming_ack=False) == (True, True, True, False)
    assert probe(count_reconciled=False) == (True, True, True, False)
    print("PASS unacknowledged handoff or unreconciled scope blocks review")
    assert probe() == (True, True, True, True)
    assert probe(touched=frozenset({"u1","u2","orphan"})) == (True, False, False, False)
    print("PASS fresh evidence expands scope; prior desk packet is not authority")


if __name__ == "__main__":
    main()

