"""Fictional conserved paper tokens; no hardware model."""
import json

BOXES = ("desk", "tray", "archive")
INITIAL = (7, 2, 0)


def stepwise(events):
    boxes = dict(zip(BOXES, INITIAL))
    for a, b, tokens in events:
        if a not in boxes or b not in boxes or a == b or tokens <= 0:
            raise ValueError("bad fictional row")
        if boxes[a] < tokens:
            raise ValueError("prefix overdraft")
        boxes[a] -= tokens
        boxes[b] += tokens
    return tuple(boxes[k] for k in BOXES)


def prefixes(events):
    for j in range(len(events) + 1):
        span = events[:j]
        balances = tuple(
            start + sum(q for a, b, q in span if b == k)
            - sum(q for a, b, q in span if a == k)
            for k, start in zip(BOXES, INITIAL)
        )
        if any(value < 0 for value in balances):
            raise ValueError("negative prefix")
    return balances


def main():
    cases = (
        ("closed_only", (), (7, 2, 0)),
        ("hidden_tray", (("desk", "tray", 7),), (0, 9, 0)),
        ("archive_retains", (("tray", "archive", 2),), (7, 0, 2)),
        ("same_total", (("desk", "tray", 2), ("tray", "archive", 1)), (5, 3, 1)),
        ("round_trip", (("desk", "tray", 4), ("tray", "desk", 4)), (7, 2, 0)),
    )
    report = {}
    for name, events, expected in cases:
        x, y = stepwise(events), prefixes(events)
        if x != expected or y != expected or sum(x) != sum(INITIAL):
            raise RuntimeError(name)
        report[name] = x
    late_credit = (("tray", "archive", 3), ("desk", "tray", 2))
    for compute in (stepwise, prefixes):
        try:
            compute(late_credit)
        except ValueError:
            continue
        raise RuntimeError("negative prefix was hidden by later credit")
    report["prefix_overdraft"] = "rejected"
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
