#!/usr/bin/env python3
"""Exact teaching fit for paired synthetic clocks; no media or device I/O."""
import argparse
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import json
import sys


class Reject(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


@dataclass(frozen=True)
class Pair:
    label: str
    x: F
    y: F
    epoch: int = 1
    reference: str = "reference-A"


@dataclass(frozen=True)
class Fit:
    a: F
    b: F
    x0: F
    y0: F
    lo: F
    hi: F
    epoch: int
    reference: str
    labels: frozenset

    def apply(self, x, epoch, reference):
        require(self.epoch == epoch, "same_source_epoch_required")
        require(self.reference == reference, "same_reference_required")
        require(self.lo <= x <= self.hi, "target_outside_calibrated_span")
        return self.y0 + self.a * (x - self.x0)


TRAIN = tuple(Pair(f"fit-{i}", F(x), F(y)) for i, (x, y) in enumerate(
    ((0, 41), (1000, 1039), (2000, 2042), (3000, 3045), (4000, 4043))))
HOLD = (Pair("verify-left", F(1500), F(3087, 2)),
        Pair("verify-right", F(3500), F(7089, 2)))
DIRTY = TRAIN[:-1] + (replace(TRAIN[-1], y=F(4063)),)


def fit(rows):
    require(len(rows) >= 2, "insufficient_anchor_count")
    labels = frozenset(r.label for r in rows)
    require(len(labels) == len(rows), "unique_event_identity_required")
    epoch = rows[0].epoch
    reference = rows[0].reference
    require(all(r.epoch == epoch for r in rows), "same_source_epoch_required")
    require(all(r.reference == reference for r in rows), "same_reference_required")
    x0 = sum((r.x for r in rows), F()) / len(rows)
    y0 = sum((r.y for r in rows), F()) / len(rows)
    sxx = sum((r.x - x0) ** 2 for r in rows)
    require(sxx > 0, "zero_calibration_span")
    sxy = sum((r.x - x0) * (r.y - y0) for r in rows)
    a = sxy / sxx
    require(a > 0, "increasing_clock_model_required")
    return Fit(a, y0 - a * x0, x0, y0, min(r.x for r in rows), max(r.x for r in rows),
               epoch, reference, labels)


def report(model, rows):
    errors = [r.y - model.apply(r.x, r.epoch, r.reference) for r in rows]
    return [*map(str, (model.a, model.b, model.x0, model.y0, sum(e**2 for e in errors))),
            list(map(str, errors))]


def verify(model, rows, tolerance=F(2)):
    require(not model.labels.intersection(r.label for r in rows),
            "independent_holdout_required")
    require(len({r.label for r in rows}) == len(rows), "unique_event_identity_required")
    out = []
    for r in rows:
        predicted = model.apply(r.x, r.epoch, r.reference)
        error = r.y - predicted
        out.append([str(predicted), str(error), abs(error) <= tolerance])
    return out


M = 1 << 32


@dataclass(frozen=True)
class Anchor:
    track: str
    epoch: int
    reference: str
    rtp: int
    ref_ms: F
    rate: int


AUDIO = Anchor("audio", 1, "media-common", M - 480, F(1000), 48000)
VIDEO = Anchor("video", 1, "media-common", 123456000, F(990), 90000)


def rtp_map(anchor, track, epoch, reference, sample, limit=10000):
    require(track == anchor.track, "same_track_required")
    require(epoch == anchor.epoch, "same_source_epoch_required")
    require(reference == anchor.reference, "same_reference_required")
    d = (sample - anchor.rtp) % M
    require(d != M // 2, "unambiguous_near_anchor_required")
    if d > M // 2:
        d -= M
    require(abs(d) <= limit, "unambiguous_near_anchor_required")
    return d, anchor.ref_ms + F(1000 * d, anchor.rate)


def rtp_demo():
    da, va = rtp_map(AUDIO, "audio", 1, "media-common", 480)
    dv, vv = rtp_map(VIDEO, "video", 1, "media-common", 123458700)
    try:
        rtp_map(VIDEO, "video", 2, "media-common", 123458700)
    except Reject as error:
        require(str(error) == "same_source_epoch_required", "unexpected_anchor_result")
        after_switch = "unknown"
    else:
        raise Reject("unexpected_anchor_result")
    return [[da, dv], [str(va), str(vv)], [1040, 1070], 1070 - 1040, after_switch]


def independent_grid():
    count = 0
    for a, b, origin, g, noise in product(
            (F(1, 2), F(1), F(2), F(1001, 1000)), range(-3, 4),
            (0, 1, 1000, 10**12), (1, 7, 100), range(-2, 3)):
        xs = [F(origin + g * i) for i in range(3)]
        es = (noise, -2 * noise, noise)
        rows = tuple(Pair(f"f{i}", x, a * x + b + es[i]) for i, x in enumerate(xs))
        got = fit(rows)
        x = F(origin) + F(g, 2)
        expected = a * x + b
        require((got.a, got.b, got.apply(x, 1, "reference-A")) == (a, b, expected),
                "finite_affine_oracle")
        exact_errors = [r.y - got.apply(r.x, r.epoch, r.reference) for r in rows]
        require(exact_errors == list(es) and sum(e**2 for e in exact_errors) == 6 * noise**2,
                "finite_residual_oracle")
        count += 1
    return count


def reverse_fit():
    return fit(tuple(replace(r, x=r.y, y=r.x) for r in TRAIN))


def evidence():
    base = fit(TRAIN)
    changed = fit(DIRTY)
    two = fit((TRAIN[0], TRAIN[-1]))
    shifted_train = tuple(replace(r, x=r.x + 10000) for r in TRAIN)
    shifted_hold = tuple(replace(r, x=r.x + 10000) for r in HOLD)
    shift = fit(shifted_train)
    return {
        "shift": [str(shift.a), str(shift.b), str(shift.x0),
                  verify(shift, shifted_hold) == verify(base, HOLD)],
        "fit": report(base, TRAIN), "holdout": verify(base, HOLD),
        "dirty_fit": report(changed, DIRTY), "dirty_holdout": verify(changed, HOLD),
        "two_points": [str(two.a), str(two.b), "0", [r[1] for r in verify(two, HOLD)]],
        "reverse_product": str(base.a * reverse_fit().a),
        "rtp": rtp_demo(), "grid": independent_grid(),
    }


def rejection(name):
    if name == "one_anchor_as_fit":
        fit(TRAIN[:1])
    elif name == "zero_span":
        fit((TRAIN[0], replace(TRAIN[1], x=TRAIN[0].x)))
    elif name == "mixed_epoch":
        fit(TRAIN[:-1] + (replace(TRAIN[-1], epoch=2),))
    elif name == "mixed_reference":
        fit(TRAIN[:-1] + (replace(TRAIN[-1], reference="reference-B"),))
    elif name == "duplicate_identity":
        fit(TRAIN + (TRAIN[0],))
    elif name == "holdout_leakage":
        verify(fit(TRAIN), (TRAIN[0],))
    elif name == "long_extrapolation":
        fit(TRAIN).apply(F(5000), 1, "reference-A")
    elif name == "monotone_violation":
        fit((TRAIN[0], replace(TRAIN[1], y=F(0))))
    elif name == "outlier_hidden_by_one_holdout":
        rows = verify(fit(DIRTY), HOLD)
        require(not rows[0][2] or all(r[2] for r in rows), "verify_all_holdouts")
    elif name == "swap_regression_inverse":
        require(fit(TRAIN).a * reverse_fit().a == 1, "inverse_map_not_refit")
    elif name == "arrival_alignment":
        _, common, at, gap, _ = rtp_demo()
        require(int(common[1]) - int(common[0]) == gap and at[1] > at[0],
                "arrival_not_media_anchor")
    elif name == "stale_rtp_anchor":
        rtp_map(VIDEO, "video", 2, "media-common", 123458700)
    elif name == "ambiguous_wrap":
        rtp_map(AUDIO, "audio", 1, "media-common", (AUDIO.rtp + M // 2) % M)
    elif name == "rounding_hides_holdout":
        base = fit(TRAIN)
        row = replace(HOLD[0], y=base.apply(HOLD[0].x, 1, "reference-A") + F(2001, 1000))
        require(verify(base, (row,))[0][2] == (round(F(2001, 1000), 2) <= 2),
                "gate_on_exact_residual")


CASES = {
    "one_anchor_as_fit": (241, "insufficient_anchor_count"),
    "zero_span": (242, "zero_calibration_span"),
    "mixed_epoch": (243, "same_source_epoch_required"),
    "mixed_reference": (244, "same_reference_required"),
    "duplicate_identity": (245, "unique_event_identity_required"),
    "holdout_leakage": (246, "independent_holdout_required"),
    "long_extrapolation": (247, "target_outside_calibrated_span"),
    "monotone_violation": (248, "increasing_clock_model_required"),
    "outlier_hidden_by_one_holdout": (249, "verify_all_holdouts"),
    "swap_regression_inverse": (250, "inverse_map_not_refit"),
    "arrival_alignment": (251, "arrival_not_media_anchor"),
    "stale_rtp_anchor": (252, "same_source_epoch_required"),
    "ambiguous_wrap": (253, "unambiguous_near_anchor_required"),
    "rounding_hides_holdout": (254, "gate_on_exact_residual"),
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
