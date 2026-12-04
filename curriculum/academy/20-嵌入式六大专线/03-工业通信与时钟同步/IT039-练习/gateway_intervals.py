"""Synthetic observations only; no frames, clock access, interfaces, or external I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
from typing import Optional


@dataclass(frozen=True)
class ClockMap:
    scale: Q
    offset: tuple
    valid_local: tuple


@dataclass(frozen=True)
class Mark:
    source: str
    source_epoch: str
    serial: int
    stage: str
    clock: str
    clock_epoch: str
    local: tuple
    basis: str = "event"
    batch: Optional[str] = None

    @property
    def domain(self):
        return self.clock, self.clock_epoch

    @property
    def identity(self):
        return self.source, self.source_epoch, self.serial


def closed(pair):
    if len(pair) != 2 or any(type(x) not in (int, Q) for x in pair) or pair[0] > pair[1]:
        raise ValueError("poorly formed synthetic interval")
    return tuple(map(Q, pair))


def reference(mark, maps):
    if mark.domain not in maps or mark.basis not in ("event", "bucket", "callback"):
        return None
    c = maps[mark.domain]
    if type(c.scale) not in (int, Q) or c.scale <= 0:
        raise ValueError("need exact positive clock scale")
    lo, hi = closed(mark.local)
    domain_lo, domain_hi = closed(c.valid_local)
    if not domain_lo <= lo <= hi <= domain_hi:
        return None
    o0, o1 = closed(c.offset)
    return lo*c.scale + o0, hi*c.scale + o1


def difference(a, b):
    return b[0] - a[1], b[1] - a[0]


def delta(a, b, maps):
    ra, rb = reference(a, maps), reference(b, maps)
    if ra is None or rb is None:
        return None
    if a.domain == b.domain:
        k = maps[a.domain].scale
        return tuple(k * d for d in difference(closed(a.local), closed(b.local)))
    return difference(ra, rb)


def relation(d):
    if d is None:
        return "clock_unproved"
    if d == (0, 0):
        return "same_stage_time_only"
    if d[1] < 0:
        return "reversed_at_observation"
    if d[0] <= 0:
        return "order_not_strictly_proved"
    return "gap_at_stated_stage"


def gap(a, b, maps):
    if a.stage != b.stage or a.stage not in ("ingress", "egress", "host"):
        return "different_observation_stage", None
    if not a.source or not a.source_epoch or a.identity[:2] != b.identity[:2]:
        return "different_or_unknown_source_era", None
    if b.serial != a.serial + 1:
        return "not_adjacent", None
    if a.basis == "callback" or b.basis == "callback":
        if (a.basis == b.basis == "callback" and a.stage == "host"
                and a.batch and a.batch == b.batch):
            if a.domain != b.domain or a.local != b.local:
                return "inconsistent_callback_metadata", None
            if reference(a, maps) is None:
                return "clock_unproved", None
            return "shared_callback_not_frame_gap", (Q(0), Q(0))
        return "not_per_event_evidence", None
    d = delta(a, b, maps)
    return relation(d), d


def transit(a, b, maps):
    if a.identity != b.identity or not a.source or not a.source_epoch:
        return "identity_not_linked", None
    if (a.stage, b.stage) != ("ingress", "egress"):
        return "wrong_path_endpoints", None
    if a.basis not in ("event", "bucket") or b.basis not in ("event", "bucket"):
        return "not_per_event_evidence", None
    d = delta(a, b, maps)
    if d is None:
        return "clock_unproved", None
    if d[1] < 0:
        return "path_order_conflict", d
    if d[0] < 0:
        return "path_order_unproved", d
    return "segment_delay_bound_only", d


def delay_change(a1, a2, b1, b2, maps):
    if a1.identity != b1.identity or a2.identity != b2.identity:
        return None
    if (a1.stage, a2.stage, b1.stage, b2.stage) != ("ingress", "ingress", "egress", "egress"):
        return None
    if any(transit(a, b, maps)[0] != "segment_delay_bound_only"
           for a, b in ((a1, b1), (a2, b2))):
        return None
    # Keep each paired inter-event delta together, preserving common offsets.
    s1, ingress = gap(a1, a2, maps)
    s2, egress = gap(b1, b2, maps)
    if s1 != "gap_at_stated_stage" or s2 != "gap_at_stated_stage":
        return None
    return difference(ingress, egress)


def fixture():
    ma = {
        ("i", "i0"): ClockMap(Q(1), (-2, 2), (90, 130)),
        ("e", "e0"): ClockMap(Q(1), (1, 3), (140, 170)),
        ("h", "h0"): ClockMap(Q(1), (-21, -19), (190, 220)),
    }
    in_marks = tuple(Mark("source-a", "boot-u", k, "ingress", "i", "i0", (t, t))
                     for k, t in enumerate((100, 110, 120), 1))
    out = tuple(replace(a, stage="egress", clock="e", clock_epoch="e0",
                        local=(t, t), batch="gateway-b") for a, t in
                zip(in_marks, (150, 153, 156)))
    host = tuple(replace(o, stage="host", clock="h", clock_epoch="h0",
                         local=(200, 200), basis="callback", batch="host-z") for o in out)
    return ma, in_marks, out, host


def check():
    maps, (i1, i2, i3), (e1, e2, e3), (h1, h2, h3) = fixture()
    bucket1 = replace(h1, basis="bucket", local=(200, 204), batch=None)
    bucket2 = replace(h2, basis="bucket", local=(200, 204), batch=None)
    altered = dict(maps)
    altered[("i", "i0")] = ClockMap(Q(3, 2), (-2, 2), (90, 130))
    other_epoch = dict(maps)
    other_epoch[("i", "i1")] = ClockMap(Q(1), (-3, 1), (90, 130))
    cases = [
        (reference(i1, maps), (98, 102)),
        (reference(e1, maps), (151, 153)),
        (reference(h1, maps), (179, 181)),
        (gap(i1, i2, maps), ("gap_at_stated_stage", (10, 10))),
        (gap(e1, e2, maps), ("gap_at_stated_stage", (3, 3))),
        (gap(e2, e3, maps), ("gap_at_stated_stage", (3, 3))),
        (gap(h1, h2, maps), ("shared_callback_not_frame_gap", (0, 0))),
        (gap(bucket1, bucket2, maps), ("order_not_strictly_proved", (-4, 4))),
        (gap(i1, i3, maps), ("not_adjacent", None)),
        (gap(i1, replace(i2, source_epoch="other"), maps), ("different_or_unknown_source_era", None)),
        (gap(i1, e2, maps), ("different_observation_stage", None)),
        (gap(i1, replace(i2, local=(99, 99)), maps), ("reversed_at_observation", (-1, -1))),
        (gap(i1, replace(i2, local=(100, 100)), maps), ("same_stage_time_only", (0, 0))),
        (gap(i1, replace(i2, local=(131, 131)), maps), ("clock_unproved", None)),
        (gap(i1, replace(i2, clock_epoch="i1"), maps), ("clock_unproved", None)),
        (gap(i1, i2, altered), ("gap_at_stated_stage", (15, 15))),
        (gap(i1, replace(i2, clock_epoch="i1"), other_epoch),
         ("gap_at_stated_stage", (5, 13))),
        (gap(h1, replace(h2, batch=None), maps), ("not_per_event_evidence", None)),
        (gap(h1, replace(h2, local=(201, 201)), maps), ("inconsistent_callback_metadata", None)),
        (transit(i1, e1, maps), ("segment_delay_bound_only", (49, 55))),
        (transit(i2, e2, maps), ("segment_delay_bound_only", (42, 48))),
        (transit(i3, e3, maps), ("segment_delay_bound_only", (35, 41))),
        (transit(i1, e2, maps), ("identity_not_linked", None)),
        (transit(i1, h1, maps), ("wrong_path_endpoints", None)),
        (transit(i1, replace(e1, clock="i", clock_epoch="i0", local=(98, 98)), maps),
         ("path_order_conflict", (-2, -2))),
        (transit(i1, replace(e1, clock="i", clock_epoch="i0", local=(99, 101)), maps),
         ("path_order_unproved", (-1, 1))),
        (transit(i1, replace(e1, clock_epoch="e9"), maps), ("clock_unproved", None)),
        (delay_change(i1, i2, e1, e2, maps), (-7, -7)),
        (difference(transit(i1, e1, maps)[1], transit(i2, e2, maps)[1]), (-13, -1)),
        (delay_change(i1, i3, e1, e3, maps), None),
        (delay_change(i1, i2, e1, h2, maps), None),
    ]
    for n, (got, want) in enumerate(cases, 1):
        assert got == want, (n, got, want)
    combinations = 0
    for k, left, right in product((Q(1), Q(3, 2), Q(2)), range(4), range(4)):
        local_map = {("i", "i0"): ClockMap(k, (-3, 5), (90, 130))}
        a = replace(i1, local=(100, 100+left))
        b = replace(i2, local=(110, 110+right))
        direct = [k*y+offset - (k*x+offset)
                  for x, y, offset in product(range(100, 101+left),
                                              range(110, 111+right), (-3, 5))]
        assert delta(a, b, local_map) == (min(direct), max(direct))
        combinations += 1
    print(f"PASS: {len(cases)} fixed checks and {combinations} exact interval combinations")
    print("ingress/egress/host:", gap(i1, i2, maps), gap(e1, e2, maps), gap(h1, h2, maps))
    print("transit bounds:", transit(i1, e1, maps), transit(i2, e2, maps), transit(i3, e3, maps))


if __name__ == "__main__":
    check()
