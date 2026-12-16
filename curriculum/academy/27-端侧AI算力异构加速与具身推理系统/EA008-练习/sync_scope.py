"""Synthetic intervals and labels only; no clocks, devices, or executions."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Milestone:
    epoch: str
    subject: str
    role: str
    clock: str
    tick: int


WHOLE = ("s1", "A")
ROLES = ("entry", "returned", "producer-done", "visible")
ROLE_PAIRS = tuple(zip(ROLES, ROLES[1:]))


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(records, identity, clock):
    seen = {}
    foreign = duplicates = 0
    for row in records:
        if (row.epoch, row.subject) != identity or row.clock != clock:
            foreign += 1
            continue
        need(row.role in ROLES, "unknown milestone")
        if row.role in seen:
            need(seen[row.role] == row.tick, "conflicting milestone")
            duplicates += 1
        else:
            seen[row.role] = row.tick
    for a, b in ROLE_PAIRS:
        if a in seen and b in seen:
            need(seen[a] <= seen[b], "inconsistent order")

    def span(a, b):
        if a not in seen or b not in seen:
            return None
        need(seen[a] <= seen[b], "reversed span")
        return seen[b] - seen[a]

    return (span("entry", "returned"), span("returned", "producer-done"),
            span("producer-done", "visible"), span("entry", "visible"),
            len(seen), foreign, duplicates)


def main():
    rows = [
        Milestone("s1", "A", "visible", "K", 12),
        Milestone("s1", "A", "entry", "K", 2),
        Milestone("s1", "A", "returned", "K", 3),
        Milestone("s1", "A", "returned", "K", 3),
        Milestone("s1", "A", "producer-done", "K", 9),
        Milestone("s0", "A", "visible", "K", 7),
        Milestone("s1", "A", "visible", "other", 8),
        Milestone("s1", "B", "visible", "K", 13),
    ]
    expected = (1, 6, 3, 10, 4, 3, 1)
    need(audit(rows, WHOLE, "K") == expected, "manual scope witness")
    need(audit(rows[::-1], WHOLE, "K") == expected, "permutation witness")
    need(audit(rows[1:], WHOLE, "K") == (1, 6, None, None, 3, 3, 1), "visible missing")
    equal = [r for r in rows if not (r.epoch == "s1" and r.subject == "A" and
            r.role == "producer-done" and r.clock == "K")]
    equal.append(Milestone("s1", "A", "producer-done", "K", 12))
    need(audit(equal, WHOLE, "K") == (1, 9, 0, 10, 4, 3, 1), "zero subspan")
    for candidate, reason in [
        (rows + [Milestone("s1", "A", "visible", "K", 11)], "conflicting milestone"),
        ([Milestone("s1", "A", "visible", "K", 8)] + rows[1:], "inconsistent order"),
    ]:
        try:
            audit(candidate, WHOLE, "K")
        except ValueError as error:
            need(str(error) == reason, "wrong rejection")
        else:
            raise RuntimeError("bad record accepted")
    print("authored ticks: entry->return=1 return->done=6 done->visible=3 total=10")
    print("one duplicate, three foreign records; permutation unchanged")
    print("missing visible is unknown, not zero; equal endpoints may yield a genuine zero")
    print("conflict and reversed evidence rejected; no clock reads, timing or system execution")


if __name__ == "__main__":
    main()
