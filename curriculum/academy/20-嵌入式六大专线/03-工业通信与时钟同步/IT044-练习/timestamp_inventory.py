"""Synthetic timestamp inventory. No networking, timestamp APIs, devices, or external I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from typing import Optional


BASE = ("fixture-flow", "origin-boot-a", 17, "attempt-1")


@dataclass(frozen=True)
class Clock:
    ratio: Q
    offsets: tuple
    valid_local: tuple


@dataclass(frozen=True)
class Stamp:
    stage: str
    source: str
    domain: tuple
    local: tuple
    key: tuple = BASE
    point: Optional[str] = None
    present: Optional[bool] = True


EXPECTED = {
    "submit": "application",
    "scheduler_edge": "kernel_scheduler",
    "tx_soft": "driver_software",
    "tx_hard": "adapter_hardware",
    "rx_hard": "adapter_hardware",
    "rx_soft": "kernel_receive",
    "app_visible": "application",
    "completion": "completion_report",
}


METRICS = {
    "before_scheduler": ("submit", "scheduler_edge"),
    "scheduler_to_driver": ("scheduler_edge", "tx_soft"),
    "driver_to_adapter": ("tx_soft", "tx_hard"),
    "hardware_point_to_point": ("tx_hard", "rx_hard"),
    "adapter_to_stack": ("rx_hard", "rx_soft"),
    "stack_to_app": ("rx_soft", "app_visible"),
    "app_to_app": ("submit", "app_visible"),
    "adapter_to_completion_notice": ("tx_hard", "completion"),
}


def span(pair):
    if len(pair) != 2 or any(type(x) not in (int, Q) for x in pair) or pair[0] > pair[1]:
        raise ValueError("invalid synthetic interval")
    return tuple(map(Q, pair))


def qualify(stamp, key, clocks):
    if stamp is None or stamp.present is not True:
        return "timestamp_missing", None
    if stamp.key != key:
        return "identity_unlinked", None
    if EXPECTED.get(stamp.stage) != stamp.source:
        return "source_not_this_stage", None
    if stamp.domain not in clocks:
        return "clock_mapping_unproved", None
    clock = clocks[stamp.domain]
    if type(clock.ratio) not in (int, Q) or clock.ratio <= 0:
        raise ValueError("invalid synthetic clock ratio")
    lo, hi = span(stamp.local)
    early, late = span(clock.valid_local)
    if not early <= lo <= hi <= late:
        return "outside_mapping_window", None
    a, b = span(clock.offsets)
    return "point_available", (lo * clock.ratio + a, hi * clock.ratio + b)


def metric(name, stamps, key, clocks):
    lookup = {s.stage: s for s in stamps}
    if len(stamps) != len(lookup):
        raise ValueError("duplicated stage is ambiguous")
    a_name, b_name = METRICS[name]
    a, b = lookup.get(a_name), lookup.get(b_name)
    first, second = qualify(a, key, clocks), qualify(b, key, clocks)
    if first[1] is None:
        return first
    if second[1] is None:
        return second
    if name == "hardware_point_to_point" and (not a.point or a.point != b.point):
        return "hardware_points_unproved_or_mismatched", None
    if a.domain == b.domain:
        a0, a1 = span(a.local)
        b0, b1 = span(b.local)
        k = clocks[a.domain].ratio
        answer = (b0-a1)*k, (b1-a0)*k
    else:
        a0, a1 = first[1]
        b0, b1 = second[1]
        answer = b0-a1, b1-a0
    if answer[1] < 0:
        return "causal_conflict", answer
    if answer[0] < 0:
        return "causal_order_unproved", answer
    return "interval_for_named_stage_only", answer


def fixture():
    a, b, ta, rb = ("soft-a", "a-1"), ("soft-b", "b-1"), ("hard-a", "ta-1"), ("hard-b", "rb-1")
    clocks = {
        a: Clock(Q(1), (-1, 1), (0, 150)),
        b: Clock(Q(1), (-152, -150), (280, 330)),
        ta: Clock(Q(1), (-74, -72), (190, 210)),
        rb: Clock(Q(1), (-366, -362), (480, 510)),
    }
    stamps = (
        Stamp("submit", "application", a, (100, 100)),
        Stamp("scheduler_edge", "kernel_scheduler", a, (107, 107)),
        Stamp("tx_soft", "driver_software", a, (115, 115)),
        Stamp("tx_hard", "adapter_hardware", ta, (200, 200), point="anchor-alpha"),
        Stamp("rx_hard", "adapter_hardware", rb, (500, 500), point="anchor-alpha"),
        Stamp("rx_soft", "kernel_receive", b, (300, 300)),
        Stamp("app_visible", "application", b, (313, 313)),
        Stamp("completion", "completion_report", a, (130, 130)),
    )
    return stamps, clocks


def check():
    stamps, clocks = fixture()
    sub, sched, txs, txh, rxh, rxs, app, done = stamps
    okay = "interval_for_named_stage_only"
    lookup = lambda name, chosen=stamps: metric(name, chosen, BASE, clocks)
    tests = [
        (lookup("before_scheduler"), (okay, (7, 7))),
        (lookup("scheduler_to_driver"), (okay, (8, 8))),
        (lookup("driver_to_adapter"), (okay, (10, 14))),
        (lookup("hardware_point_to_point"), (okay, (6, 12))),
        (lookup("adapter_to_stack"), (okay, (10, 16))),
        (lookup("stack_to_app"), (okay, (13, 13))),
        (lookup("app_to_app"), (okay, (60, 64))),
        (lookup("adapter_to_completion_notice"), (okay, (1, 5))),
        (lookup("hardware_point_to_point", (txh, replace(rxh, point="tail")))[0],
         "hardware_points_unproved_or_mismatched"),
        (lookup("hardware_point_to_point", (replace(txh, point=None), rxh))[0],
         "hardware_points_unproved_or_mismatched"),
        (lookup("hardware_point_to_point", (replace(done, stage="tx_hard"), rxh))[0],
         "source_not_this_stage"),
        (lookup("hardware_point_to_point", (txh, replace(rxh, present=None)))[0], "timestamp_missing"),
        (lookup("before_scheduler", (replace(sub, local=(0, 0)), sched)), (okay, (107, 107))),
        (lookup("before_scheduler", (replace(sub, local=(0, 0), present=False), sched))[0],
         "timestamp_missing"),
        (lookup("hardware_point_to_point", (txh, replace(rxh, domain=("hard-b", "old"))))[0],
         "clock_mapping_unproved"),
        (lookup("hardware_point_to_point", (txh, replace(rxh, local=(511, 511))))[0],
         "outside_mapping_window"),
        (lookup("hardware_point_to_point", (txh, replace(rxh, key=BASE[:-1]+("attempt-2",))))[0],
         "identity_unlinked"),
        (lookup("hardware_point_to_point", (txh, replace(rxh, local=(489, 489)))),
         ("causal_order_unproved", (-5, 1))),
        (lookup("hardware_point_to_point", (txh, replace(rxh, local=(480, 480)))),
         ("causal_conflict", (-14, -8))),
        (lookup("app_to_app", (sub, app)), (okay, (60, 64))),
        (lookup("app_to_app", tuple(reversed(stamps))), (okay, (60, 64))),
    ]
    for i, (got, want) in enumerate(tests, 1):
        assert got == want, (i, got, want)
    invalid = (
        lambda: span((2, 1)),
        lambda: lookup("app_to_app", stamps + (sub,)),
        lambda: qualify(sub, BASE, {sub.domain: Clock(Q(0), (0, 0), (0, 150))}),
    )
    for verify in invalid:
        try:
            verify()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid classroom input accepted")
    from itertools import product
    combinations = 0
    for first, second, offset in product(range(98, 103), range(106, 111), (-2, 0, 2)):
        mapped = {sub.domain: Clock(Q(3, 2), (offset-1, offset+1), (0, 150))}
        got = metric("before_scheduler",
                     (replace(sub, local=(first, first)), replace(sched, local=(second, second))),
                     BASE, mapped)
        want = Q(3, 2)*(second-first)
        assert got == (okay, (want, want))
        combinations += 1
    print(f"PASS: {len(tests)+len(invalid)} fixed checks and {combinations} clock-offset contrasts")
    for name in METRICS:
        print(name, lookup(name))


if __name__ == "__main__":
    check()
