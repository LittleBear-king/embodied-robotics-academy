"""Synthetic evidence packets only. No acquisition, hardware, or network."""
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Optional


@dataclass(frozen=True)
class Design:
    key: tuple = ("revision-c", "assembly-blue")
    trunk: tuple = ("west", "middle", "east")
    stubs: tuple = (("spur", "middle", "side"),)
    terms: tuple = (("west", 120), ("east", 120))


@dataclass(frozen=True)
class Visual:
    key: tuple
    coverage: frozenset
    marks: tuple
    stubs_seen: tuple
    complete_route: bool = False


@dataclass(frozen=True)
class Static:
    key: tuple
    port: str
    mode: str
    measured: tuple


@dataclass(frozen=True)
class Wave:
    key: tuple
    point: str
    mode: str
    clock: str
    coverage: tuple
    stable_from: tuple
    had_recrossing_inside_window: Optional[bool]


def drawing(d):
    if len(d.trunk) != 3 or len(set(d.trunk)) != 3:
        return "outside_linear_contract"
    ends = {d.trunk[0], d.trunk[-1]}
    names, tips = set(), set()
    for name, tap, tip in d.stubs:
        if name in names or tap not in d.trunk[1:-1] or tip in d.trunk or tip in tips:
            return "outside_linear_contract"
        names.add(name)
        tips.add(tip)
    positions = [site for site, _ in d.terms]
    if set(positions) != ends or len(positions) != len(ends):
        return "placement_mismatch"
    return "plan_match"


def visual(d, v):
    if v is None:
        return "missing"
    if v.key != d.key:
        return "unlinked"
    needed = set(d.trunk) | {tip for _, _, tip in d.stubs}
    expected = {site for site, _ in d.terms} & v.coverage
    if not set(v.marks) <= v.coverage:
        return "inconsistent_coverage"
    if set(v.marks) != expected:
        return "visible_mismatch"
    if not set(v.stubs_seen) <= set(d.stubs):
        return "visible_mismatch"
    if v.complete_route and set(v.stubs_seen) != set(d.stubs):
        return "visible_mismatch"
    if needed <= v.coverage and v.complete_route:
        return "visible_agreement"
    return "partial_visible_agreement"


def parallel(terms):
    resistors = [x for _, x in terms]
    if not resistors or any(type(x) is not int or x <= 0 for x in resistors):
        return None
    return 1 / sum(Fraction(1, x) for x in resistors)


def valid_interval(pair):
    return len(pair) == 2 and all(type(x) is int for x in pair) and pair[0] <= pair[1]


def static(d, row):
    if row is None:
        return "missing"
    if row.key != d.key:
        return "unlinked"
    if row.port != "pair-at-west" or row.mode != "ideal-passive":
        return "wrong_context"
    expected = parallel(d.terms)
    if expected is None:
        return "no_static_model"
    if not valid_interval(row.measured) or row.measured[0] < 0:
        return "bad_interval"
    low, high = row.measured
    model_low, model_high = expected - 2, expected + 2
    if high < model_low or low > model_high:
        return "outside_static_model"
    if model_low <= low and high <= model_high:
        return "consistent_with_static_model"
    return "static_overlap_undecided"


def waveform(d, row):
    if row is None:
        return "missing"
    if row.key != d.key:
        return "unlinked"
    if (row.point, row.mode, row.clock) != ("east-receiver", "classroom-run", "shared-ns"):
        return "wrong_context"
    if not valid_interval(row.coverage) or not valid_interval(row.stable_from):
        return "bad_interval"
    start, end = row.coverage
    early, late = row.stable_from
    if not start <= early <= late <= end:
        return "bad_interval"
    if not start <= 100 <= 120 <= end or row.had_recrossing_inside_window is None:
        return "insufficient_window"
    if row.had_recrossing_inside_window or early > 100:
        return "window_mismatch"
    if late > 100:
        return "timing_boundary_uncertain"
    return "window_match_only"


def audit(d, v=None, s=None, w=None):
    return drawing(d), visual(d, v), static(d, s), waveform(d, w)


def check():
    d = Design()
    moved = replace(d, terms=(("west", 120), ("middle", 120)))
    branched = replace(d, stubs=d.stubs + (("spur-2", "middle", "side-2"),))
    v = Visual(d.key, frozenset(("west", "middle", "east", "side")),
               ("west", "east"), d.stubs, True)
    s = Static(d.key, "pair-at-west", "ideal-passive", (59, 61))
    w = Wave(d.key, "east-receiver", "classroom-run", "shared-ns", (0, 130),
             (90, 100), False)
    other = ("revision-c", "assembly-silver")
    cases = [
        (audit(d), ("plan_match", "missing", "missing", "missing")),
        (audit(d, v, s, w), ("plan_match", "visible_agreement",
                            "consistent_with_static_model", "window_match_only")),
        (drawing(moved), "placement_mismatch"),
        (drawing(replace(d, terms=d.terms + (("east", 120),))), "placement_mismatch"),
        (drawing(replace(d, trunk=("west", "middle", "west"))), "outside_linear_contract"),
        (drawing(replace(d, stubs=(("spur", "west", "side"),))), "outside_linear_contract"),
        (drawing(branched), "plan_match"),
        (parallel(d.terms), Fraction(60)),
        (parallel(moved.terms), Fraction(60)),
        (parallel((("west", 120), ("east", 90))), Fraction(360, 7)),
        (visual(d, replace(v, key=other)), "unlinked"),
        (visual(d, replace(v, marks=("west", "middle"))), "visible_mismatch"),
        (visual(d, replace(v, coverage=frozenset(("west",)),
                           marks=("west",), stubs_seen=(), complete_route=False)),
         "partial_visible_agreement"),
        (visual(d, replace(v, coverage=frozenset(("west",)))), "inconsistent_coverage"),
        (visual(d, replace(v, stubs_seen=(("spur", "west", "side"),))), "visible_mismatch"),
        (visual(branched, v), "visible_mismatch"),
        (static(d, s), "consistent_with_static_model"),
        (static(moved, s), "consistent_with_static_model"),
        (static(d, replace(s, measured=(58, 62))), "consistent_with_static_model"),
        (static(d, replace(s, measured=(62, 64))), "static_overlap_undecided"),
        (static(d, replace(s, measured=(63, 64))), "outside_static_model"),
        (static(d, replace(s, measured=(61, 59))), "bad_interval"),
        (static(d, replace(s, port="unidentified")), "wrong_context"),
        (static(d, replace(s, mode="other")), "wrong_context"),
        (static(d, replace(s, key=("revision-old", "assembly-blue"))), "unlinked"),
        (static(replace(d, terms=()), s), "no_static_model"),
        (waveform(d, w), "window_match_only"),
        (waveform(d, replace(w, stable_from=(100, 100))), "window_match_only"),
        (waveform(d, replace(w, stable_from=(100, 101))), "timing_boundary_uncertain"),
        (waveform(d, replace(w, stable_from=(101, 105))), "window_mismatch"),
        (waveform(d, replace(w, had_recrossing_inside_window=True)), "window_mismatch"),
        (waveform(d, replace(w, had_recrossing_inside_window=None)), "insufficient_window"),
        (waveform(d, replace(w, coverage=(0, 119))), "insufficient_window"),
        (waveform(d, replace(w, coverage=(0, 120))), "window_match_only"),
        (waveform(d, replace(w, stable_from=(90, 131))), "bad_interval"),
        (waveform(d, replace(w, point="west-receiver")), "wrong_context"),
        (waveform(d, replace(w, clock="other")), "wrong_context"),
        (waveform(d, replace(w, key=other)), "unlinked"),
    ]
    for index, (got, expected) in enumerate(cases, 1):
        assert got == expected, (index, got, expected)
    print(f"PASS: {len(cases)} offline evidence checks")


if __name__ == "__main__":
    check()
