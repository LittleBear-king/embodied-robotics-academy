#!/usr/bin/env python3
"""Synthetic frame intervals and signed alignment. No media or device I/O."""
import argparse
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
import json
import sys
from typing import Optional


class Reject(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


@dataclass(frozen=True)
class Frame:
    epoch: int
    name: str
    start: int
    end: int

    @property
    def key(self):
        return f"{self.epoch}:{self.name}"

    @property
    def mid(self):
        return F(self.start + self.end, 2)


@dataclass(frozen=True)
class Request:
    title: str
    target: str
    lo: int
    hi: int
    reference: Optional[str] = "common"


FRAMES = (
    Frame(1, "F0", 0, 40), Frame(1, "F1", 40, 80),
    Frame(1, "F2", 80, 140), Frame(1, "F3", 140, 160),
    Frame(1, "F4", 170, 210), Frame(2, "F1", 210, 250),
    Frame(2, "G1", 250, 290),
)
REQUESTS = (
    Request("C01", "1:F1", 65, 65), Request("C02", "1:F1", 80, 80),
    Request("C03", "1:F2", 140, 140), Request("C04", "1:F3", 160, 160),
    Request("C05", "1:F1", 79, 81), Request("C06", "1:F3", 159, 161),
    Request("C07", "1:F2", 130, 130), Request("C08", "1:F1", 225, 225),
    Request("C09", "1:F4", 209, 210), Request("C10", "1:F1", 65, 65, None),
    Request("C11", "1:F0", -1, -1), Request("C12", "1:F2", 80, 80),
    Request("C13", "2:G1", 290, 290), Request("C14", "1:F2", 79, 79),
)


def sorted_frames(frames):
    order = tuple(sorted(frames, key=lambda f: f.start))
    require(bool(order), "nonempty_timeline_required")
    require(all(f.start < f.end for f in order), "positive_frame_duration_required")
    require(len({f.key for f in order}) == len(order), "unique_frame_key_required")
    require(all(l.end <= r.start for l, r in zip(order, order[1:])),
            "nonoverlapping_timeline_required")
    return order


def choices(frames, lo, hi):
    require(lo <= hi, "ordered_observation_required")
    zones = [(None, frames[0].start, "outside")]
    for i, f in enumerate(frames):
        zones.append((f.start, f.end, f.key))
        if i + 1 < len(frames) and f.end < frames[i + 1].start:
            zones.append((f.end, frames[i + 1].start, "gap"))
    zones.append((frames[-1].end, None, "outside"))
    return list(dict.fromkeys(
        label for start, end, label in zones
        if (start is None or hi >= start) and (end is None or lo < end)
    ))


def result(order, request):
    target = next(f for f in order if f.key == request.target)
    if request.reference != "common":
        return ["unmapped", [], None]
    possible = choices(order, request.lo, request.hi)
    if len(possible) != 1:
        return ["indeterminate", possible, None]
    only = possible[0]
    if only in ("gap", "outside"):
        return [only, possible, None]
    actual = next(f for f in order if f.key == only)
    if actual.epoch != target.epoch:
        return ["wrong_generation", possible, None]
    group = [f.key for f in order if f.epoch == target.epoch]
    displacement = group.index(actual.key) - group.index(target.key)
    return ["aligned" if displacement == 0 else "shifted", possible, displacement]


def exact_text(value):
    value = F(value)
    return value.numerator if value.denominator == 1 else str(value)


def proxy(order, r):
    require(r.reference == "common", "common_reference_required")
    frame = next(f for f in order if f.key == r.target)
    return [[exact_text(t - pivot) for t in (r.lo, r.hi)]
            for pivot in (frame.start, frame.mid)]


def marker(r, onset_lo=60, onset_hi=66):
    return [r.lo - onset_hi, r.hi - onset_lo]


def nearest_start(order, t):
    return min(order, key=lambda f: (abs(f.start - t), f.start)).key


def held_at(order, t):
    own = choices(order, t, t)
    if own == ["gap"]:
        return [f.key for f in order if f.end <= t][-1]
    return own[0]


def finite_oracle():
    count = 0
    for width_a, gap, width_b in product(range(1, 4), range(3), range(1, 4)):
        b = width_a + gap
        end = b + width_b
        frames = (Frame(1, "A", 0, width_a), Frame(1, "B", b, end))
        for lo, hi in combinations_with_replacement(range(-1, 11), 2):
            # Cell oracle: all labelled integer endpoints and half-way points.
            buckets = []
            for t in map(lambda i: F(i, 2), range(lo * 2, hi * 2 + 1)):
                if t < 0 or t >= end:
                    label = "outside"
                elif t < width_a:
                    label = "1:A"
                elif t < b:
                    label = "gap"
                else:
                    label = "1:B"
                if label not in buckets:
                    buckets.append(label)
            require(choices(frames, lo, hi) == buckets, "finite_partition_oracle")
            require(bool(buckets), "nonempty_observation_oracle")
            count += 1
    return count


def evidence():
    order = sorted_frames(FRAMES)
    outcomes = {r.title: result(order, r) for r in REQUESTS}
    return {
        "rows": outcomes,
        "summary": [len(REQUESTS), *(sum(v[0] == p for v in outcomes.values()) for p in
                     ("aligned", "shifted", "gap", "indeterminate", "wrong_generation",
                      "unmapped", "outside"))],
        "proxy": {r.title: proxy(order, r) for r in REQUESTS
                  if outcomes[r.title][0] in ("aligned", "shifted")},
        "marker": marker(REQUESTS[0]),
        "fractional_proxy": proxy(order, replace(REQUESTS[0], lo=F(398, 5), hi=F(398, 5))),
        "rounding_contrast": [choices(order, F(398, 5), F(398, 5)),
                              choices(order, 80, 80)],
        "nearest": [choices(order, 130, 130)[0], nearest_start(order, 130)],
        "hold": [choices(order, 160, 160)[0], held_at(order, 160)],
        "vfr": [f.end - f.start for f in order[1:4]],
        "reordered": outcomes == {r.title: result(sorted_frames(FRAMES[::-1]), r)
                                  for r in REQUESTS},
        "grid": finite_oracle(),
    }


def rejection(name):
    order = sorted_frames(FRAMES)
    if name == "right_endpoint_olds":
        before = choices(order, F(398, 5), F(398, 5))
        require(choices(order, 80, 80) == before, "half_open_display_interval")
    elif name == "nearest_pts_is_selected_frame":
        require(nearest_start(order, 130) == choices(order, 130, 130)[0],
                "containment_not_nearest_start")
    elif name == "fixed_fps_from_ordinal":
        a, b = proxy(order, REQUESTS[1]), proxy(order, REQUESTS[2])
        require(a[0] == b[0], "local_frame_durations_required")
    elif name == "unauthorized_hold":
        require(choices(order, 160, 160)[0] == held_at(order, 160),
                "no_implicit_hold_in_gap")
    elif name == "midpoint_of_audio_band":
        require(choices(order, 79, 81) == choices(order, 80, 80),
                "all_possible_frame_slots_required")
    elif name == "unknown_reference_is_zero":
        proxy(order, REQUESTS[9])
    elif name == "reused_name_across_epoch":
        require(result(order, REQUESTS[7])[0] != "wrong_generation",
                "frame_generation_required")
    elif name == "pts_is_physical_marker":
        require(proxy(order, REQUESTS[0])[0] == marker(REQUESTS[0]),
                "physical_marker_witness_required")
    elif name == "closed_tail_after_last":
        require(choices(order, 290, 290) == ["2:G1"], "no_frame_at_exclusive_end")
    elif name == "decode_arrival_order_is_pts_order":
        before = [f.key for f in FRAMES[::-1] if f.epoch == 1]
        wrong = before.index("1:F2") - before.index("1:F1")
        require(wrong == result(order, REQUESTS[1])[-1], "order_by_presentation_time")
    elif name == "nearest_cutoff_misses_earliness":
        require(result(order, REQUESTS[13])[-1] >= 0, "signed_frame_displacement_required")
    elif name == "center_error_fails_identity_gate":
        r = REQUESTS[6]
        require(abs(proxy(order, r)[1][0]) <= 10 or result(order, r)[0] != "aligned",
                "distinguish_proxy_and_frame_identity")
    elif name == "overlap_guesses_first":
        sorted_frames(order[:2] + (replace(order[2], start=79),) + order[3:])
    elif name == "partial_coverage_is_alignment":
        require(len([k for k in choices(order, 159, 161) if k != "gap"])
                == len(choices(order, 159, 161)), "gap_must_remain_possible")


CASES = {
    "right_endpoint_olds": (241, "half_open_display_interval"),
    "nearest_pts_is_selected_frame": (242, "containment_not_nearest_start"),
    "fixed_fps_from_ordinal": (243, "local_frame_durations_required"),
    "unauthorized_hold": (244, "no_implicit_hold_in_gap"),
    "midpoint_of_audio_band": (245, "all_possible_frame_slots_required"),
    "unknown_reference_is_zero": (246, "common_reference_required"),
    "reused_name_across_epoch": (247, "frame_generation_required"),
    "pts_is_physical_marker": (248, "physical_marker_witness_required"),
    "closed_tail_after_last": (249, "no_frame_at_exclusive_end"),
    "decode_arrival_order_is_pts_order": (250, "order_by_presentation_time"),
    "nearest_cutoff_misses_earliness": (251, "signed_frame_displacement_required"),
    "center_error_fails_identity_gate": (252, "distinguish_proxy_and_frame_identity"),
    "overlap_guesses_first": (253, "nonoverlapping_timeline_required"),
    "partial_coverage_is_alignment": (254, "gap_must_remain_possible"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--evidence", action="store_true")
    modes.add_argument("--reject", choices=CASES)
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
