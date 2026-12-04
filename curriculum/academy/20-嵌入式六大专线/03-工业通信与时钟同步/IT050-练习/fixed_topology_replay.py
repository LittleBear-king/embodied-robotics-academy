from dataclasses import dataclass, replace
from itertools import product

REVISION = "paper-topology-1"
KEY = (REVISION, "status", 4, 1)
CLOCKS = {("source", 1): (0, 0), ("bridge", 1): (10, 14),
          ("receiver", 1): (3, 5), ("application", 1): (0, 0)}
ROLES = {
    "sample": "A", "src_first": "A", "src_last": "A",
    "in_last": "S", "eligible": "S", "out_first": "S", "out_last": "S",
    "receive_last": "B", "adopt": "B",
}
METRICS = {
    "source_prepare": ("sample", "src_first"),
    "source_serialize": ("src_first", "src_last"),
    "first_leg": ("src_last", "in_last"),
    "bridge_prepare": ("in_last", "eligible"),
    "bridge_queue": ("eligible", "out_first"),
    "bridge_to_start": ("in_last", "out_first"),
    "bridge_serialize": ("out_first", "out_last"),
    "second_leg": ("out_last", "receive_last"),
    "one_way": ("src_first", "receive_last"),
    "destination_to_use": ("receive_last", "adopt"),
    "sample_to_use": ("sample", "adopt"),
}


@dataclass(frozen=True)
class Event:
    key: tuple[str, str, int, int]
    anchor: str
    role: str
    clock: tuple[str, int]
    at: int
    error: int = 0


@dataclass(frozen=True)
class Cell:
    interval: tuple[int, int] | None = None
    unmeasured: str = ""

    def __post_init__(self):
        if (self.interval is None) == (not self.unmeasured):
            raise ValueError("exactly one evidence column required")


def index_events(events):
    index, quarantined = {}, 0
    for event in events:
        if event.error < 0:
            raise ValueError("negative error")
        if (event.key[0] != REVISION or event.anchor not in ROLES
                or ROLES[event.anchor] != event.role):
            quarantined += 1
        else:
            index.setdefault((event.key, event.anchor), set()).add(event)
    return index, quarantined


def span(index, clocks, key, start_anchor, end_anchor):
    ends = [index.get((key, anchor), set()) for anchor in (start_anchor, end_anchor)]
    missing = [anchor for anchor, found in zip((start_anchor, end_anchor), ends) if not found]
    conflict = [anchor for anchor, found in zip((start_anchor, end_anchor), ends) if len(found) > 1]
    reasons = [f"MISSING:{a}" for a in missing] + [f"ANCHOR_CONFLICT:{a}" for a in conflict]
    if reasons:
        return Cell(unmeasured=";".join(reasons))
    a, b = [next(iter(found)) for found in ends]
    d = b.at - a.at
    e = a.error + b.error
    if a.clock == b.clock:
        lo, hi = d-e, d+e
    else:
        lost = sorted({c for c in (a.clock, b.clock) if c not in clocks})
        if lost:
            return Cell(unmeasured="UNMAPPED:" + ",".join(f"{n}@{g}" for n, g in lost))
        alo, ahi = clocks[a.clock]
        blo, bhi = clocks[b.clock]
        lo, hi = d + blo - ahi - e, d + bhi - alo + e
    if hi < 0:
        return Cell(unmeasured="ORDER_CONFLICT")
    if lo < 0:
        return Cell(unmeasured="ORDER_UNCERTAIN")
    return Cell((lo, hi))


def report(events, clocks, key=KEY):
    if any(lo > hi for lo, hi in clocks.values()):
        raise ValueError("reversed clock interval")
    index, excluded = index_events(events)
    return {m: span(index, clocks, key, *anchors) for m, anchors in METRICS.items()}, excluded


def deadline(cell, limit):
    if cell.interval is None:
        return "UNKNOWN"
    lo, hi = cell.interval
    return "ON_TIME" if hi <= limit else "LATE" if lo > limit else "STRADDLES"


def fixture():
    rows = [
        ("sample", "source", 0), ("src_first", "source", 10),
        ("src_last", "source", 18), ("in_last", "bridge", 9),
        ("eligible", "bridge", 18), ("out_first", "bridge", 28),
        ("out_last", "bridge", 36), ("receive_last", "receiver", 49),
        ("adopt", "application", 61),
    ]
    return [Event(KEY, anchor, ROLES[anchor], (clock, 1), t)
            for anchor, clock, t in rows]


def main():
    fixed = 0
    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    rows = fixture()
    main_report, excluded = report(rows, CLOCKS)
    eq(excluded, 0)
    eq({k: c.interval for k, c in main_report.items()}, {
        "source_prepare": (10,10), "source_serialize": (8,8), "first_leg": (1,5),
        "bridge_prepare": (9,9), "bridge_queue": (10,10), "bridge_to_start": (19,19),
        "bridge_serialize": (8,8), "second_leg": (2,8), "one_way": (42,44),
        "destination_to_use": (7,9), "sample_to_use": (61,61),
    })
    eq(deadline(main_report["one_way"], 44), "ON_TIME")
    eq(deadline(main_report["one_way"], 43), "STRADDLES")
    eq(deadline(main_report["one_way"], 41), "LATE")
    no_use = report(rows[:-1], CLOCKS)[0]
    eq(no_use["one_way"], main_report["one_way"])
    eq(no_use["sample_to_use"].unmeasured, "MISSING:adopt")
    eq(deadline(no_use["sample_to_use"], 65), "UNKNOWN")
    no_ready = report([r for r in rows if r.anchor != "eligible"], CLOCKS)[0]
    eq(no_ready["bridge_to_start"].interval, (19,19))
    eq(no_ready["bridge_prepare"].unmeasured, "MISSING:eligible")
    eq(no_ready["bridge_queue"].unmeasured, "MISSING:eligible")
    no_ref = report(rows, {k: v for k, v in CLOCKS.items() if k[0] in ("source", "application")})[0]
    eq(no_ref["bridge_queue"].interval, (10,10))
    eq(no_ref["first_leg"].unmeasured, "UNMAPPED:bridge@1")
    eq(no_ref["one_way"].unmeasured, "UNMAPPED:receiver@1")
    eq(report([replace(r, clock=("source", 2)) if r.anchor == "src_last" else r
               for r in rows], CLOCKS)[0]["source_serialize"].unmeasured, "UNMAPPED:source@2")
    eq(report(rows[::-1]+[rows[5]], CLOCKS), (main_report, excluded))
    conflict = report(rows+[replace(rows[5], at=35)], CLOCKS)[0]
    eq(conflict["bridge_queue"].unmeasured, "ANCHOR_CONFLICT:out_first")
    eq(conflict["one_way"], main_report["one_way"])
    quarantined = report(rows+[replace(rows[7], role="A"),
                               replace(rows[7], key=("other", *KEY[1:]))], CLOCKS)
    eq(quarantined, (main_report, 2))
    attempt2 = (REVISION, "status", 4, 2)
    moved = rows[:7] + [replace(rows[7], key=attempt2)] + rows[8:]
    eq(report(moved, CLOCKS)[0]["one_way"].unmeasured, "MISSING:receive_last")
    eq(report(moved, CLOCKS, attempt2)[0]["one_way"].unmeasured, "MISSING:src_first")
    eq(report(rows[:5]+[replace(rows[5], at=18)]+rows[6:], CLOCKS)[0]["bridge_queue"].interval, (0,0))
    eq(report(rows[:5]+[replace(rows[5], at=16)]+rows[6:], CLOCKS)[0]["bridge_queue"].unmeasured,
       "ORDER_CONFLICT")
    eq(report(rows[:5]+[replace(rows[5], at=18, error=1)]+rows[6:], CLOCKS)[0]["bridge_queue"].unmeasured,
       "ORDER_UNCERTAIN")

    variants = 0
    for bridge_offset, rx_offset, bridge_error, recv_error in product(
            range(10,15), range(3,6), range(-1,2), range(-1,2)):
        rows_err = [replace(r, error=1) if r.anchor in ("out_last", "receive_last") else r
                    for r in rows]
        bounds = report(rows_err, CLOCKS)[0]
        exact = (49 + rx_offset + recv_error) - (36 + bridge_offset + bridge_error)
        lo, hi = bounds["second_leg"].interval
        assert lo <= exact <= hi
        assert bounds["bridge_queue"].interval == (10,10)
        variants += 1

    print("SYNTHETIC ONLY; no physical delay measured")
    print("metric | replay_delay_ticks | unmeasured_reason")
    for metric, cell in no_ready.items():
        value = "" if cell.interval is None else str(cell.interval)
        print(f"{metric} | {value} | {cell.unmeasured}")
    print(f"PASS: {fixed} fixed checks, {variants} common-offset and event-error contrasts")


if __name__ == "__main__":
    main()
