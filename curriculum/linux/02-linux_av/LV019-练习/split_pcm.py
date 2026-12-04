"""Deterministic, in-memory exercise: no media, device, process or network."""
import argparse
import csv
import sys
from dataclasses import dataclass, replace


# A step: capture production (None = disabled), relay capture read limit,
# relay playback write limit, and playback demand (None = disabled).
NORMAL = ((3, 3, 0, None), (4, 2, 3, 2), (None, 3, 2, 1),
          (None, 1, 2, 2), (None, 0, 0, 2))
FAULT = ((6, 2, 2, 4), (None, 2, 0, None), (None, 0, 2, 2))
CAPACITY = (4, 3, 4)


@dataclass(frozen=True)
class Row:
    tick: int
    before: tuple
    offered: tuple
    accepted: tuple
    discarded: tuple
    read: tuple
    wrote: tuple
    consumed: tuple
    pad: int
    after: tuple
    events: tuple


def events(overrun, underrun):
    return tuple(event for event in (
        ("capture", "overrun", overrun), ("playback", "underrun", underrun)
    ) if event[2])


def simulate(plan):
    q = ((), (), ())
    next_id = 1
    rows = []
    for tick, (offer, read_limit, write_limit, due) in enumerate(plan):
        a, b, c = q
        offered = tuple(range(next_id, next_id + (offer or 0)))
        next_id += len(offered)
        free = CAPACITY[0] - len(a)
        accepted, discarded = offered[:free], offered[free:]
        a += accepted
        take = min(read_limit, CAPACITY[1] - len(b))
        read, a = a[:take], a[take:]
        b += read
        give = min(write_limit, CAPACITY[2] - len(c)) if due is not None else 0
        wrote, b = b[:give], b[give:]
        c += wrote
        consumed, c = c[:due or 0], c[due or 0:]
        pad = (due or 0) - len(consumed)
        q_next = (a, b, c)
        rows.append(Row(tick, q, offered, accepted, discarded, read,
                        wrote, consumed, pad, q_next, events(len(discarded), pad)))
        q = q_next
    return tuple(rows)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(plan, rows):
    require(len(plan) == len(rows), "window")
    last = ((), (), ())
    next_id = 1
    for i, (step, row) in enumerate(zip(plan, rows)):
        offer, read_limit, write_limit, due = step
        require(row.tick == i and row.before == last, "continuity")
        require(len(row.offered) == (offer or 0), "source-count")
        for token in row.offered:
            require(token == next_id, "source-id")
            next_id += 1
        a, b, c = last
        require(row.accepted + row.discarded == row.offered
                and len(row.accepted) == min(len(row.offered), CAPACITY[0] - len(a)),
                "capture-admission")
        old_capture = a + row.accepted
        require(len(row.read) == min(read_limit, len(old_capture), CAPACITY[1] - len(b))
                and old_capture[:len(row.read)] == row.read, "capture-transfer")
        old_bridge = b + row.read
        require(len(row.wrote) == (0 if due is None else min(
            write_limit, len(old_bridge), CAPACITY[2] - len(c)))
            and old_bridge[:len(row.wrote)] == row.wrote, "playback-admission")
        old_playback = c + row.wrote
        require(len(row.consumed) == min(due or 0, len(old_playback)), "real-credit")
        require(row.consumed == old_playback[:len(row.consumed)], "fifo-output")
        require(row.pad == (due or 0) - len(row.consumed), "playback-demand")
        require(row.after == (old_capture[len(row.read):], old_bridge[len(row.wrote):],
                              old_playback[len(row.consumed):]), "queue-owner")
        expected = []
        if row.discarded:
            expected.append(("capture", "overrun", len(row.discarded)))
        if row.pad:
            expected.append(("playback", "underrun", row.pad))
        require(tuple(expected) == row.events, "event-ledger")
        last = row.after
    return (sum(len(r.offered) for r in rows), sum(len(r.discarded) for r in rows),
            sum(len(r.consumed) for r in rows), sum(r.pad for r in rows),
            tuple(len(q) for q in last))


def verify():
    normal = simulate(NORMAL)
    fault = simulate(FAULT)
    require(audit(NORMAL, normal) == (7, 0, 7, 0, (0, 0, 0)), "normal-total")
    require(audit(FAULT, fault) == (6, 2, 4, 2, (0, 0, 0)), "fault-total")
    require(tuple(tuple(map(len, r.after)) for r in normal)
            == ((0, 3, 0), (4, 0, 1), (1, 1, 2), (0, 0, 2), (0, 0, 0)),
            "normal-path")
    require(tuple(token for r in normal for token in r.consumed) == tuple(range(1, 8)),
            "normal-identity")
    require(tuple(token for r in fault for token in r.consumed) == (1, 2, 3, 4),
            "fault-identity")
    require(fault[0].events == (("capture", "overrun", 2), ("playback", "underrun", 2))
            and fault[1].after == ((), (3, 4), ()) and not fault[1].events,
            "fault-pause")
    require(reject("reordered-frames") == 245, "negative-order")
    print("PASS normal offered=7 real=7 retained=0")
    print("PASS asymmetric offered=6 cap_drop=2 due=6 play_pad=2")
    print("PASS identity separate_events=2 wrong_order_rejected=1")


def reject(name):
    index, reason = {
        "cross-direction": (0, "event-ledger"),
        "synthetic-credit": (1, "real-credit"),
        "dropped-bridge": (2, "queue-owner"),
        "merged-event": (3, "event-ledger"),
        "reordered-frames": (4, "fifo-output"),
        "wrong-owner": (5, "queue-owner"),
        "incomplete-tail": (6, "window"),
    }[name]
    plan = NORMAL if index == 4 else FAULT
    rows = list(simulate(plan))
    if index == 0:
        rows[0] = replace(rows[0], events=(("playback", "overrun", 2),
                                            ("capture", "underrun", 2)))
    elif index == 1:
        rows[0] = replace(rows[0], consumed=(1, 2, 0, 0), pad=0)
    elif index == 2:
        rows[1] = replace(rows[1], after=((), (), ()))
    elif index == 3:
        rows[0] = replace(rows[0], events=(("common", "xrun", 4),))
    elif index == 4:
        rows[1] = replace(rows[1], consumed=(2, 1))
    elif index == 5:
        rows[1] = replace(rows[1], after=((), (), (3, 4)))
    else:
        rows.pop()
    try:
        audit(plan, rows)
    except ValueError as exc:
        require(str(exc) == reason, "wrong-rejection: " + str(exc))
        return 241 + index
    raise ValueError("negative-accepted")


def receipt():
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(("run", "tick", "owner", "capacity", "offered_or_due", "accepted_or_real",
                "lost_or_padded", "before", "after", "event", "event_frames", "state"))
    for name, plan in (("normal", NORMAL), ("fault", FAULT)):
        rows = simulate(plan)
        audit(plan, rows)
        for row, step in zip(rows, plan):
            offer, _, _, due = step
            w.writerow((name, row.tick, "capture", CAPACITY[0], len(row.offered),
                        len(row.accepted), len(row.discarded), len(row.before[0]),
                        len(row.after[0]), "overrun" if row.discarded else "none",
                        len(row.discarded), "off" if offer is None else "enabled"))
            w.writerow((name, row.tick, "bridge", CAPACITY[1], len(row.read), len(row.wrote),
                        0, len(row.before[1]), len(row.after[1]), "none", 0,
                        "flow" if row.read or row.wrote else "idle"))
            w.writerow((name, row.tick, "playback", CAPACITY[2], due or 0,
                        len(row.consumed), row.pad, len(row.before[2]),
                        len(row.after[2]), "underrun" if row.pad else "none",
                        row.pad, "off" if due is None else "enabled"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    options = ap.add_mutually_exclusive_group()
    options.add_argument("--csv", action="store_true")
    options.add_argument("--reject", choices=(
        "cross-direction", "synthetic-credit", "dropped-bridge", "merged-event",
        "reordered-frames", "wrong-owner", "incomplete-tail"))
    args = ap.parse_args()
    if args.reject:
        status = reject(args.reject)
        print("REJECT", args.reject)
        return status
    if args.csv:
        receipt()
    else:
        verify()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
