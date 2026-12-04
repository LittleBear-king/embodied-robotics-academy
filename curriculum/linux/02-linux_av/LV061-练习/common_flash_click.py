#!/usr/bin/env python3
"""Synthetic shared-trigger observations; no audio/video media and no device I/O."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations_with_replacement, product
import json
import sys
from typing import Optional


class Reject(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Reject(reason)


@dataclass(frozen=True)
class Interval:
    lo: int
    hi: int

    def __post_init__(self):
        require(self.lo <= self.hi, "ordered_interval_required")

    def add(self, other):
        return Interval(self.lo + other.lo, self.hi + other.hi)

    def minus(self, other):
        return Interval(self.lo - other.hi, self.hi - other.lo)

    def pair(self):
        return [self.lo, self.hi]

    def center(self):
        return Fraction(self.lo + self.hi, 2)


ZERO = Interval(0, 0)


@dataclass(frozen=True)
class Trial:
    event: str
    generation: int
    motif: str
    trigger: int
    source_skew: Optional[Interval]


@dataclass(frozen=True)
class Observation:
    event: str
    generation: int
    motif: str
    kind: str
    local: Interval
    shift: Optional[Interval]
    arrival: Optional[int] = None

    def common(self):
        if self.shift is None:
            raise Reject("common_clock_mapping_required")
        return self.local.add(self.shift)


ROWS = (
    (100, (106, 110), (112, 113), (0, 0)),
    (200, (223, 227), (209, 210), (-1, 1)),
    (300, (307, 317), (321, 322), (0, 0)),
    (400, (1408, 1412), (920, 921), (6, 8)),
    (500, (507, 511), (516, 517), None),
    (600, (612, 616), None, (0, 0)),
    (620, (627, 631), (630, 631), (0, 0)),
    (700, (704, 710), (710, 711), (0, 0)),
    (800, (807, 811), (812, 813), (0, 0)),
    (900, (905, 907), (909, 910), (0, 0)),
    (1000, (1007, 1011), (1021, 1022), (0, 0)),
    (1100, (1108, 1110), (1117, 1118), (0, 0)),
    (1200, (1206, 1208), (1220, 1221), (0, 0)),
)


def fixture():
    trials, observations = [], []
    for i, (trigger, video, audio, witness) in enumerate(ROWS, 1):
        label = f"E{i:02}"
        motif = "tag-" + label
        trials.append(Trial(label, 1, motif, trigger,
                            Interval(*witness) if witness is not None else None))
        video_shift = Interval(-1000, -1000) if i == 4 else ZERO
        observations.append(Observation(label, 1, motif, "video", Interval(*video),
                                        video_shift, 149 if i == 1 else None))
        if audio is not None:
            audio_shift = (Interval(-500, -500) if i == 4
                           else None if i == 9 else ZERO)
            observations.append(Observation(label, 2 if i == 8 else 1, motif, "audio",
                                            Interval(*audio), audio_shift,
                                            122 if i == 1 else None))
        if i == 10:
            observations.append(Observation(label, 1, motif, "audio",
                                            Interval(913, 914), ZERO))
    return trials, observations


def choose(trial, observations, kind):
    related = [r for r in observations
               if (r.event, r.motif, r.kind) == (trial.event, trial.motif, kind)]
    valid = [r for r in related if r.generation == trial.generation]
    if len(valid) > 1:
        raise Reject("ambiguous_" + kind)
    if not valid:
        raise Reject("wrong_generation" if related else "missing_" + kind)
    return valid[0]


def gate(band, tolerance):
    if band.hi < -tolerance or band.lo > tolerance:
        return "fail"
    if -tolerance <= band.lo and band.hi <= tolerance:
        return "pass"
    return "indeterminate"


def score(trial, observations):
    try:
        video = choose(trial, observations, "video").common()
        audio = choose(trial, observations, "audio").common()
    except Reject as error:
        reason = str(error)
        if reason == "common_clock_mapping_required":
            reason = "unmapped_clock"
        return [None, None, reason]
    require(min(video.lo, audio.lo) >= trial.trigger, "causal_fixture")
    observed = audio.minus(video)
    if trial.source_skew is None:
        return [observed.pair(), None, "unknown_source_skew"]
    residual = observed.minus(trial.source_skew)
    return [observed.pair(), residual.pair(), gate(residual, 10)]


def sample_bounds(block_start, index, rate):
    require(index > 0 and rate > 0, "sample_bracket_required")
    tick = Fraction(1000, rate)
    return block_start + (index - 1) * tick, block_start + index * tick


def finite_check():
    ranges = [range(a, b + 1) for a, b in combinations_with_replacement(range(-2, 3), 2)]
    comparisons = 0
    for v, a, s in product(ranges, repeat=3):
        possible = {ta - tv - skew for ta, tv, skew in product(a, v, s)}
        by_formula = Interval(a.start, a[-1]).minus(Interval(v.start, v[-1]))
        by_formula = by_formula.minus(Interval(s.start, s[-1]))
        require(by_formula.pair() == [min(possible), max(possible)],
                "finite_interval_extrema")
        for t in range(5):
            permitted = set(range(-t, t + 1))
            want = ("pass" if possible <= permitted else
                    "fail" if possible.isdisjoint(permitted) else "indeterminate")
            require(gate(by_formula, t) == want, "finite_classification_oracle")
            comparisons += 1
    return comparisons


def nearest(trial, observations):
    video = choose(trial, observations, "video").common().center()
    return min((o for o in observations if o.kind == "audio" and o.shift is not None
                and o.generation == trial.generation),
               key=lambda o: abs(o.common().center() - video))


def evidence():
    trials, observations = fixture()
    out = {t.event: score(t, observations) for t in trials}
    counts = [sum(r[-1] == kind for r in out.values())
              for kind in ("pass", "fail", "indeterminate")]
    a = choose(trials[0], observations, "audio")
    v = choose(trials[0], observations, "video")
    return {
        "rows": out, "summary": [len(trials), *counts, len(trials) - sum(counts)],
        "endpoint_delta": [a.arrival - v.arrival, out["E01"][0]],
        "nearest_trap": [trials[5].event, nearest(trials[5], observations).event],
        "sampling": [str(t) for t in sample_bounds(96, 768, 48000)],
        "arrival_order_invariant": out == {
            t.event: score(t, list(reversed(observations))) for t in trials
        },
        "mapping_example": Interval(17, 18).add(Interval(90, 92)).minus(
            Interval(4, 6).add(Interval(100, 101))).pair(),
        "grid": finite_check(),
    }


def rejection(name):
    trials, observations = fixture()
    def row(i):
        return score(trials[i - 1], observations)

    if name == "trigger_means_simultaneous":
        require(trials[4].source_skew == ZERO, "source_skew_witness_required")
    elif name == "nearest_pairs_missing":
        t = trials[5]
        require(nearest(t, observations).event == t.event, "same_event_identity_required")
    elif name == "stale_generation_pairs":
        t = trials[7]
        r = next(o for o in observations if o.event == t.event and o.kind == "audio")
        require(r.generation == t.generation, "same_generation_required")
    elif name == "duplicate_pick_best":
        choose(trials[9], observations, "audio")
    elif name == "arrival_equals_marker":
        a, v = (choose(trials[0], observations, name) for name in ("audio", "video"))
        band = Interval(*row(1)[0])
        require(band.lo <= a.arrival - v.arrival <= band.hi, "endpoint_semantics_required")
    elif name == "missing_clock_is_zero":
        choose(trials[8], observations, "audio").common()
    elif name == "midpoint_certifies":
        band = Interval(*row(3)[1])
        optimistic_pass = -10 <= band.center() <= 10
        require(not optimistic_pass or gate(band, 10) == "pass", "entire_interval_required")
    elif name == "overlap_is_fail":
        band = Interval(*row(11)[1])
        require(band.hi <= 10 or gate(band, 10) == "fail", "disjoint_interval_required")
    elif name == "strict_boundary_only":
        band = Interval(*row(12)[1])
        strict = -10 < band.lo and band.hi < 10
        require(strict or gate(band, 10) != "pass", "inclusive_tolerance_required")
    elif name == "source_adjust_sign":
        observed, residual, _ = row(4)
        require(Interval(*observed).add(trials[3].source_skew).pair() == residual,
                "subtract_source_skew")
    elif name == "same_sided_corners":
        observed, residual, _ = row(2)
        s = trials[1].source_skew
        require([observed[0] - s.lo, observed[1] - s.hi] == residual,
                "opposite_interval_corners")
    elif name == "first_sample_as_point":
        lo, hi = sample_bounds(96, 768, 48000)
        require(lo == hi, "sample_bracket_required")
    elif name == "reversed_interval_allowed":
        Interval(8, 7)
    elif name == "repeat_average_hides_failure":
        a, b = (Interval(*row(i)[1]) for i in (2, 13))
        average = (a.center() + b.center()) / 2
        require(abs(average) > 10 or (gate(a, 10) == "pass" and gate(b, 10) == "pass"),
                "preserve_per_event_failures")


CASES = {
    "trigger_means_simultaneous": (241, "source_skew_witness_required"),
    "nearest_pairs_missing": (242, "same_event_identity_required"),
    "stale_generation_pairs": (243, "same_generation_required"),
    "duplicate_pick_best": (244, "ambiguous_audio"),
    "arrival_equals_marker": (245, "endpoint_semantics_required"),
    "missing_clock_is_zero": (246, "common_clock_mapping_required"),
    "midpoint_certifies": (247, "entire_interval_required"),
    "overlap_is_fail": (248, "disjoint_interval_required"),
    "strict_boundary_only": (249, "inclusive_tolerance_required"),
    "source_adjust_sign": (250, "subtract_source_skew"),
    "same_sided_corners": (251, "opposite_interval_corners"),
    "first_sample_as_point": (252, "sample_bracket_required"),
    "reversed_interval_allowed": (253, "ordered_interval_required"),
    "repeat_average_hides_failure": (254, "preserve_per_event_failures"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true")
    mode.add_argument("--reject", choices=CASES)
    args = parser.parse_args()
    if args.evidence:
        try:
            print(json.dumps(evidence(), sort_keys=True))
            return 0
        except Reject as error:
            print(f"UNVERIFIED: {error}", file=sys.stderr)
            return 70
    status, reason = CASES[args.reject]
    try:
        rejection(args.reject)
    except Reject as error:
        if str(error) == reason:
            print(f"{args.reject}: {reason}", file=sys.stderr)
            return status
        print(f"UNVERIFIED: {error}", file=sys.stderr)
        return 70
    print(f"UNVERIFIED: {args.reject} was not rejected", file=sys.stderr)
    return 70


if __name__ == "__main__":
    sys.exit(main())
