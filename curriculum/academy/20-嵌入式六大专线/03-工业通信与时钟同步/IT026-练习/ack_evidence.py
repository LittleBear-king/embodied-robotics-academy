"""Offline classification of invented evidence records, not frames or I/O."""
from dataclasses import dataclass, replace
from typing import Optional


@dataclass(frozen=True)
class Key:
    target: str = "unit-A"
    epoch: str = "boot-k"
    request: str = "req-q"
    revision: str = "plan-v"


@dataclass(frozen=True)
class Row:
    phase: str
    producer: str
    outcome: str
    key: Key = Key()
    attempt: str = ""
    reference: str = ""
    available: Optional[tuple] = (6, 6)
    trusted: bool = True


def deadline_status(row, deadline):
    if row.available is None:
        return "undated"
    low, high = row.available
    if low < 0 or high < low:
        return "bad_interval"
    if high <= deadline:
        return "by_cutoff"
    if low > deadline:
        return "after_cutoff"
    return "straddles"


def audit(rows, key=Key(), attempts=("a1", "a2"), cutoff=10):
    slots = {a: set() for a in attempts}
    observed, receipts, claims = set(), set(), set()
    notes = set()
    for row in rows:
        if row.key != key:
            notes.add("wrong_key")
            continue
        if row.phase == "tap":
            if row.trusted and row.producer in {"host_monitor", "host_sender"}:
                if row.producer == "host_monitor" and row.outcome == "local_copy":
                    observed.add("local_on_monitor")
                    continue
                if row.producer == "host_sender" and row.outcome == "own_echo":
                    observed.add("own_socket_echo")
                    continue
            observed.add("origin_unknown")
            continue
        if not row.trusted:
            notes.add("untrusted_producer")
            continue
        if row.phase == "slot" and row.producer == "link_observer":
            if row.attempt not in slots or row.outcome not in {"yes", "no"}:
                notes.add("slot_not_qualified")
                continue
            slots[row.attempt].add(row.outcome)
            continue
        if (row.phase, row.producer, row.outcome) == (
                "receipt", "delivery_agent", "accepted"):
            receipts.add("accepted")
            continue
        if row.phase != "application" or row.producer != "unit_A_ledger":
            notes.add("wrong_scope")
            continue
        if row.outcome == "entered":
            notes.add("entry_not_adoption")
            continue
        if row.outcome not in {"adopted", "rejected"} or not row.reference:
            notes.add("business_not_qualified")
            continue
        disposition = deadline_status(row, cutoff)
        if disposition != "by_cutoff":
            notes.add(disposition)
            continue
        claims.add((row.outcome, row.reference))

    def state(values, fallback="unknown"):
        if not values:
            return fallback
        if len(values) > 1:
            return "conflict"
        return next(iter(values))

    business = state(claims)
    if isinstance(business, tuple):
        business = business[0]
    return {
        "slots": {attempt: state(values) for attempt, values in slots.items()},
        "tap": tuple(sorted(observed)),
        "receipt": state(receipts),
        "business": business,
        "business_evidence": tuple(sorted(claims)),
        "notes": tuple(sorted(notes)),
    }


def test():
    yes = Row("slot", "link_observer", "yes", attempt="a1")
    no = replace(yes, outcome="no")
    local = Row("tap", "host_monitor", "local_copy")
    echo = Row("tap", "host_sender", "own_echo")
    signed = Row("receipt", "delivery_agent", "accepted")
    adopted = Row("application", "unit_A_ledger", "adopted", reference="commit-f")
    denied = replace(adopted, outcome="rejected", reference="decision-j")
    weak = [yes, local, echo, signed]
    cases = [
        ([], "business", "unknown"),
        ([], "slots", {"a1": "unknown", "a2": "unknown"}),
        ([yes], "slots", {"a1": "yes", "a2": "unknown"}),
        ([no], "slots", {"a1": "no", "a2": "unknown"}),
        ([yes, no], "slots", {"a1": "conflict", "a2": "unknown"}),
        ([no, replace(yes, attempt="a2")], "slots", {"a1": "no", "a2": "yes"}),
        ([replace(yes, attempt="wrong")], "notes", ("slot_not_qualified",)),
        ([local], "tap", ("local_on_monitor",)),
        ([echo], "tap", ("own_socket_echo",)),
        ([replace(local, trusted=False)], "tap", ("origin_unknown",)),
        ([replace(local, outcome="own_echo")], "tap", ("origin_unknown",)),
        ([signed], "receipt", "accepted"),
        ([replace(signed, producer="host_monitor")], "receipt", "unknown"),
        (weak, "business", "unknown"),
        (weak + [adopted], "business", "adopted"),
        ([adopted], "slots", {"a1": "unknown", "a2": "unknown"}),
        ([no, adopted], "business", "adopted"),
        ([yes, denied], "business", "rejected"),
        ([adopted, denied], "business", "conflict"),
        ([adopted, adopted], "business_evidence", (("adopted", "commit-f"),)),
        ([adopted, replace(adopted, reference="other")], "business", "conflict"),
        ([replace(adopted, producer="host_monitor")], "business", "unknown"),
        ([replace(adopted, producer="delivery_agent")], "business", "unknown"),
        ([replace(adopted, trusted=False)], "notes", ("untrusted_producer",)),
        ([replace(adopted, reference="")], "notes", ("business_not_qualified",)),
        ([replace(adopted, outcome="entered")], "notes", ("entry_not_adoption",)),
        ([replace(adopted, available=(7, 10))], "business", "adopted"),
        ([replace(adopted, available=(10, 10))], "business", "adopted"),
        ([replace(adopted, available=(10, 11))], "notes", ("straddles",)),
        ([replace(adopted, available=(11, 11))], "notes", ("after_cutoff",)),
        ([replace(adopted, available=None)], "notes", ("undated",)),
        ([replace(adopted, available=(9, 8))], "notes", ("bad_interval",)),
    ]
    for part in ("target", "epoch", "request", "revision"):
        wrong = replace(Key(), **{part: "other"})
        cases.append((weak + [replace(adopted, key=wrong)], "business", "unknown"))
    for number, (rows, field, expected) in enumerate(cases, 1):
        actual = audit(rows)[field]
        assert actual == expected, (number, field, actual, expected)
    from itertools import permutations
    complete = weak + [adopted, denied]
    result = audit(complete)
    for ordering in permutations(complete):
        assert audit(ordering) == result
    print("PASS: %d fixed checks and 720 order permutations" % len(cases))


if __name__ == "__main__":
    test()
