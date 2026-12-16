"""Purely synthetic readiness ledger. It never loads or publishes a model."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    offset: int
    epoch: str
    candidate: str
    profile: str
    probe: str
    outcome: str


POLICY = {"alpha": 2, "beta": 2}


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def audit(events, epoch="g1", candidate="c1", lo=10, hi=20):
    if lo >= hi:
        raise ValueError("invalid interval")
    count = dict.fromkeys(POLICY, 0)
    accepted_ids = {}
    duplicates = outdated = outside = failures = 0
    for row in events:
        if not lo <= row.offset < hi:
            outside += 1
            continue
        if (row.epoch, row.candidate) != (epoch, candidate):
            outdated += 1
            continue
        if row.profile not in POLICY or row.outcome not in {"ok", "fail"}:
            raise ValueError("unsupported evidence")
        key = row.probe
        fields = (row.profile, row.outcome)
        if key in accepted_ids:
            if accepted_ids[key] != fields:
                raise ValueError("conflicting identity")
            duplicates += 1
            continue
        accepted_ids[key] = fields
        if row.outcome == "ok":
            count[row.profile] += 1
        else:
            failures += 1
    ready = not failures and all(count[p] >= want for p, want in POLICY.items())
    return tuple(count.values()), duplicates, outdated, outside, failures, ready


def main():
    original = [
        Event(10, "g1", "c1", "alpha", "a1", "ok"),
        Event(11, "g1", "c1", "alpha", "a1", "ok"),
        Event(12, "g1", "c1", "alpha", "a2", "ok"),
        Event(13, "g1", "c1", "beta", "b1", "ok"),
        Event(14, "g0", "c1", "beta", "b2", "ok"),
        Event(15, "g1", "other", "beta", "b2", "ok"),
        Event(20, "g1", "c1", "beta", "b2", "ok"),
    ]
    passing = original + [Event(19, "g1", "c1", "beta", "b2", "ok")]
    failing = passing + [Event(19, "g1", "c1", "alpha", "a3", "fail")]
    cases = [
        ("blocked", original, ((2, 1), 1, 2, 1, 0, False)),
        ("covered", passing, ((2, 2), 1, 2, 1, 0, True)),
        ("failure-veto", failing, ((2, 2), 1, 2, 1, 1, False)),
        ("record-order-invariant", list(reversed(passing)), ((2, 2), 1, 2, 1, 0, True)),
    ]
    for title, events, expected in cases:
        result = audit(events)
        need(result == expected, title)
        print(f"{title}: counts={result[0]} duplicates={result[1]} "
              f"wrong_identity={result[2]} outside={result[3]} "
              f"failures={result[4]} ready={result[5]}")
    try:
        audit(passing + [Event(19, "g1", "c1", "alpha", "b2", "ok")])
    except ValueError as error:
        need(str(error) == "conflicting identity", "wrong conflict rejection")
    else:
        raise RuntimeError("duplicate probe with different meaning was accepted")
    print("conflicting probe identity rejected; synthetic readiness only; no publication")


if __name__ == "__main__":
    main()
