#!/usr/bin/env python3
"""Synthetic time-error decomposition: no real clocks, I/O, or media."""
import argparse
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import json
import sys
from typing import Optional


class Reject(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


@dataclass(frozen=True)
class Witness:
    epoch: int
    t: int
    lo: int
    hi: int


@dataclass(frozen=True)
class Row:
    epoch: int
    t: int
    observed: int
    path: Optional[Witness]


def make_rows(epoch, times, observed, paths):
    return tuple(Row(epoch, t, value, Witness(epoch, t, p, p))
                 for t, value, p in zip(times, observed, paths))


S1 = make_rows(1, (0, 10, 20, 30, 40, 50), (7000, 7308, 7592, 7892, 8208, 8500),
               (1000, 1100, 1200, 1300, 1400, 1500))
S2 = make_rows(2, (50, 60, 70, 80, 90), (-3000, -3256, -3488, -3756, -4000),
               (2000, 1900, 1800, 1700, 1600))


def witness(row):
    w = row.path
    require(w is not None, "nonclock_path_witness_required")
    require(w.epoch == row.epoch, "same_epoch_path_witness_required")
    require(w.t == row.t, "same_time_path_witness_required")
    require(w.lo <= w.hi, "path_bounds_invalid")
    return w


def point_clock(row):
    w = witness(row)
    require(w.lo == w.hi, "interval_not_point")
    return row.observed - w.lo


@dataclass(frozen=True)
class Trend:
    t0: int
    until: int
    phase: F
    rate: F
    residuals: tuple

    def prediction(self, t):
        return self.phase + self.rate * (t - self.t0)

    def evidence(self):
        return [self.t0, self.until, str(self.phase), str(self.rate),
                list(map(str, self.residuals))]


def decompose(rows, with_path=True):
    require(len(rows) >= 2, "distinct_support_times_required")
    left, right = rows[0], rows[-1]
    require(all(row.epoch == left.epoch for row in rows), "same_epoch_required")
    require(all(l.t < r.t for l, r in zip(rows, rows[1:])), "distinct_support_times_required")
    values = [point_clock(r) if with_path else r.observed for r in rows]
    a = F(values[0])
    rate = F(values[-1] - values[0], right.t - left.t)
    rem = tuple(v - a - rate * (r.t - left.t) for r, v in zip(rows, values))
    return Trend(left.t, right.t, a, rate, rem)


def boundary(left, right):
    require(left.epoch != right.epoch and left.t == right.t, "paired_boundary_required")
    raw = right.observed - left.observed
    corrected = point_clock(right) - point_clock(left)
    return [raw, corrected, raw - corrected]


def rate_between(left, right):
    require(left.epoch == right.epoch, "step_not_same_epoch_rate")
    require(left.t < right.t, "distinct_support_times_required")
    return F(right.observed - left.observed, right.t - left.t)


def twin_worlds():
    first = (6000, 20, 1000, 10)
    second = (6500, -5, 500, 35)
    noise = (0, 8, -8, -8, 8, 0)

    def predicted(parameters):
        b, r, p, q = parameters
        return [b + r * item.t + p + q * item.t + e for item, e in zip(S1, noise)]

    raw = [row.observed for row in S1]
    return [list(first), list(second), predicted(first) == predicted(second) == raw]


BOUNDED_LEFT = replace(S1[0], path=Witness(1, 0, 900, 1100))
BOUNDED_RIGHT = replace(S1[-1], path=Witness(1, 50, 1300, 1700))


def bounds(left, right, same_witness_rate: Optional[int] = None):
    a, b = witness(left), witness(right)
    require(left.epoch == right.epoch, "same_epoch_required")
    d = right.t - left.t
    require(d > 0, "distinct_support_times_required")
    db = (b.lo - a.hi, b.hi - a.lo)
    if same_witness_rate is not None:
        known = same_witness_rate * d
        require(db[0] <= known <= db[1], "shared_path_contradicts_bounds")
        db = (known, known)
    dy = right.observed - left.observed
    return [
        [str(left.observed - a.hi), str(left.observed - a.lo)],
        [str(F(dy - db[1], d)), str(F(dy - db[0], d))],
    ]


def rate_ppm(us, elapsed, unit):
    seconds = F(elapsed) if unit == "s" else F(elapsed, 1000)
    require(unit in ("s", "ms") and seconds > 0, "ppm_time_unit_required")
    return F(us) / seconds


def independent_grid():
    n = 0
    for phase, slope, path_rate, start, span, noise in product(
            range(-2, 3), range(-2, 3), range(-2, 3),
            (0, 12, 10**12), (2, 4, 8, 20), (-1, 0, 1)):
        x = (start, start + span // 2, start + span)
        p = [7 + path_rate * (t - start) for t in x]
        y = [phase + slope * (t - start) + w + e
             for t, w, e in zip(x, p, (0, noise, 0))]
        rows = make_rows(3, x, y, p)
        got = decompose(rows)
        raw = decompose(rows, False)
        require((got.t0, got.phase, got.rate, got.residuals) == (start, phase, slope,
                (0, noise, 0)), "finite_clock_oracle")
        require((raw.phase, raw.rate, raw.residuals) == (phase + 7, slope + path_rate,
                (0, noise, 0)), "finite_apparent_trend_oracle")
        n += 1
    return n


def evidence():
    a, b = map(decompose, (S1, S2))
    return {
        "raw": [decompose(x, False).evidence() for x in (S1, S2)],
        "clock": [a.evidence(), b.evidence()],
        "holdouts": [[int(abs(e) > 10) for e in x.residuals[1:-1]] for x in (a, b)],
        "boundary": boundary(S1[-1], S2[0]),
        "single_offset": [point_clock(S1[0]) - int(a.phase),
                          point_clock(S1[-1]) - int(a.phase)],
        "center": [20, str(a.prediction(20)), str(a.rate), str(a.residuals[2])],
        "phantom_rate": str(F(S2[-1].observed - S1[0].observed, 90)),
        "twins": twin_worlds(),
        "bounded": bounds(BOUNDED_LEFT, BOUNDED_RIGHT),
        "common_error": bounds(BOUNDED_LEFT, BOUNDED_RIGHT, same_witness_rate=10),
        "ppm_examples": [str(rate_ppm(1000, 50, "s")), str(rate_ppm(-600, 40, "s")),
                         str(rate_ppm(1, 1, "ms"))],
        "grid": independent_grid(),
    }


def rejection(name):
    if name == "raw_slope_as_clock":
        decompose(tuple(replace(r, path=None) for r in S1))
    elif name == "single_point_rate":
        decompose(S1[:1])
    elif name == "mix_generations":
        decompose(S1 + S2)
    elif name == "missing_path_as_zero":
        decompose(S1[:2] + (replace(S1[2], path=None),) + S1[3:])
    elif name == "reset_as_rate":
        rate_between(S1[-1], S2[0])
    elif name == "transfer_constant_to_clock":
        a, b, equal = twin_worlds()
        require(not equal or a[0] == b[0], "phase_requires_path_witness")
    elif name == "ignore_pivot":
        trend = decompose(S1)
        require(trend.prediction(20) == trend.phase, "reference_origin_required")
    elif name == "force_continuity":
        require(boundary(S1[-1], S2[0])[1] == 0, "preserve_observed_epoch_step")
    elif name == "mean_hides_residual":
        residual = decompose(S2).residuals
        require(sum(residual) != 0 or all(abs(e) <= 10 for e in residual),
                "preserve_local_limit_failure")
    elif name == "ranged_witness_as_point":
        point_clock(BOUNDED_LEFT)
    elif name == "assume_cancellation":
        require(bounds(BOUNDED_LEFT, BOUNDED_RIGHT)[1][0]
                == bounds(BOUNDED_LEFT, BOUNDED_RIGHT)[1][1], "shared_uncertainty_required")
    elif name == "ppm_wrong_unit":
        require(rate_ppm(1, 1, "ms") == 1, "ppm_time_unit_required")
    elif name == "treat_residual_as_phase":
        trend = decompose(S1)
        require(trend.prediction(20) == point_clock(S1[2]), "residual_not_phase_coefficient")
    elif name == "stale_path_witness":
        point_clock(replace(S2[0], path=S1[-1].path))


CASES = {
    "raw_slope_as_clock": (241, "nonclock_path_witness_required"),
    "single_point_rate": (242, "distinct_support_times_required"),
    "mix_generations": (243, "same_epoch_required"),
    "missing_path_as_zero": (244, "nonclock_path_witness_required"),
    "reset_as_rate": (245, "step_not_same_epoch_rate"),
    "transfer_constant_to_clock": (246, "phase_requires_path_witness"),
    "ignore_pivot": (247, "reference_origin_required"),
    "force_continuity": (248, "preserve_observed_epoch_step"),
    "mean_hides_residual": (249, "preserve_local_limit_failure"),
    "ranged_witness_as_point": (250, "interval_not_point"),
    "assume_cancellation": (251, "shared_uncertainty_required"),
    "ppm_wrong_unit": (252, "ppm_time_unit_required"),
    "treat_residual_as_phase": (253, "residual_not_phase_coefficient"),
    "stale_path_witness": (254, "same_epoch_path_witness_required"),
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
