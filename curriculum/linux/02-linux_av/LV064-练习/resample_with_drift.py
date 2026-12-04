#!/usr/bin/env python3
"""Exact synthetic resampling grids; no media, clocks, devices or network."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
import sys


class Reject(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


class Resampler:
    def __init__(self, step, epoch=1, changes=None):
        require(step > 0, "positive_step_required")
        self.step = step
        self.epoch = epoch
        self.changes = {} if changes is None else changes
        self.items = []
        self.phase = F(0)
        self.output = 0

    def push(self, start, data, epoch=1):
        require(epoch == self.epoch, "same_source_epoch_required")
        require(start == len(self.items), "contiguous_input_required")
        self.items.extend(data)
        found = []
        while self.phase <= len(self.items) - 1:
            k = self.output
            i = self.phase.numerator // self.phase.denominator
            mu = self.phase - i
            value = F(self.items[i])
            if mu:
                value = (1 - mu) * value + mu * self.items[i + 1]
            found.append((k, self.phase, value))
            if k in self.changes:
                self.step = self.changes[k]
                require(self.step > 0, "positive_step_required")
            self.phase += self.step
            self.output += 1
        return found


MAIN = list(range(103))
STEP = F(51, 50)
BLOCKS = (1, 49, 1, 1, 50, 1)


def run(data, step, blocks, changes=None):
    worker = Resampler(step, changes=changes)
    got, progress = [], []
    start = 0
    for size in blocks:
        rows = worker.push(start, data[start:start + size])
        got.extend(rows)
        progress.append(len(rows))
        start += size
    require(start == len(data), "fixture_partition_required")
    return got, progress


def checked_value(data, phase):
    i = phase.numerator // phase.denominator
    offset = phase - i
    require(0 <= i < len(data) and (not offset or i + 1 < len(data)),
            "both_neighbors_required")
    return F(data[i]) if not offset else (1 - offset) * data[i] + offset * data[i + 1]


def serial(row):
    return [row[0], str(row[1]), str(row[2])]


def alias_demo():
    # s denotes sqrt(2)/2; only even indices (rational values) survive.
    lo = ["1", "s", "0", "-s", "-1", "-s", "0", "s"]
    hi = ["1", "-s", "0", "s", "-1", "s", "0", "-s"]
    positions, _ = run([0] * 8, F(2), (8,))
    require(all(x.denominator == 1 for _, x, _ in positions), "alias_grid_contract")
    indices = [int(x) for _, x, _ in positions]
    return [[lo[i] for i in indices], [hi[i] for i in indices], lo != hi]


def independent_grid():
    n_tests = 0
    for a, b, n in product(range(1, 7), range(1, 7), range(1, 9)):
        step = F(a, b)
        src = [3 * i - 7 for i in range(n)]
        expected = [(k, F(k * a, b), F(3 * k * a, b) - 7)
                    for k in range(43) if k * a <= (n - 1) * b]
        for mask in range(1 << (n - 1)):
            cuts = [0, *(i for i in range(1, n) if mask & (1 << (i - 1))), n]
            blocks = [r - l for l, r in zip(cuts, cuts[1:])]
            actual, block_counts = run(src, step, blocks)
            require(actual == expected, "finite_grid_value_or_phase")
            cumulative_in = cumulative_out = 0
            for used, out in zip(blocks, block_counts):
                cumulative_in += used
                cumulative_out += out
                want = sum(k * a <= (cumulative_in - 1) * b for k in range(43))
                require(cumulative_out == want, "finite_block_support_oracle")
            n_tests += 1
    return n_tests


def expected_rate_effect(rate, ppm, seconds):
    frac = F(ppm, 10**6)
    return F(rate * seconds) * frac, F(seconds * 1000) * frac


def evidence():
    regular, increments = run(MAIN, STEP, BLOCKS)
    relabeled, _ = run(MAIN, F(1), (103,))
    wrong, _ = run(MAIN, 1 / STEP, (103,))
    require(regular == run(MAIN, STEP, (103,))[0], "whole_block_divergence")
    change = {50: F(49, 50)}
    adaptive, _ = run(MAIN, STEP, BLOCKS, change)
    require(adaptive == run(MAIN, STEP, (103,), change)[0], "adaptive_block_divergence")
    first, _ = run([0, 1], STEP, (1, 1))
    prefix, _ = run([0], STEP, (1,))
    complete, _ = run([0, 1, 2], STEP, (1, 1, 1))
    delta = expected_rate_effect(48000, 20, 60)
    return {
        "ratios": [str(STEP), str(1 / STEP), str(1 / (1 + F(20, 10**6)))],
        "counts": [len(MAIN), len(regular), len(relabeled), len(wrong)],
        "increments": increments,
        "marker": [[n, k, str(F(k * 1000, 100)), str(F(n * 1000, 100))]
                   for n, k in ((51, 50), (102, 100))],
        "fractional": [serial(regular[k]) for k in (1, 49, 99)],
        "source_support": [len(prefix), len(first), serial(complete[-1])],
        "adaptive": [[k, str(adaptive[k][1])] for k in (49, 50, 51, 100)],
        "adaptive_end": [len(adaptive), *serial(adaptive[-1]), adaptive[:51] == regular[:51]],
        "realistic_count_delta": list(map(str, delta)),
        "alias": alias_demo(), "grid": independent_grid(),
    }


def rejection(name):
    baseline, _ = run(MAIN, STEP, (103,))
    if name == "relabel_is_conversion":
        require(run(MAIN, F(1), (103,))[0] == baseline, "output_grid_requires_resampling")
    elif name == "invert_step":
        require(len(run(MAIN, 1 / STEP, (103,))[0]) == len(baseline),
                "source_positions_per_output_required")
    elif name == "drop_closed_end":
        require(len([r for r in baseline if r[1] < 102]) == len(baseline),
                "exact_supported_endpoint_required")
    elif name == "round_target_index":
        require(round(baseline[1][1]) == baseline[1][1], "retain_fractional_phase")
    elif name == "missing_right_neighbor":
        checked_value([0, 1], F(51, 50))
    elif name == "reset_at_block":
        left = run(MAIN[:52], STEP, (52,))[0]
        right = run(MAIN[52:], STEP, (51,))[0]
        restarted = left + [(k + len(left), x + 52, y) for k, x, y in right]
        require(restarted == baseline, "preserve_output_phase_across_blocks")
    elif name == "cut_as_flush_padding":
        truncated = MAIN[:-1]
        correct = run(truncated, STEP, (102,))[0]
        padded = run(truncated + [0], STEP, (103,))[0]
        require(len(correct) == len(padded), "no_unspecified_tail_samples")
    elif name == "reanchor_rate_update":
        require(50 * F(49, 50) == baseline[50][1], "continuous_phase_required")
    elif name == "skip_input_gap":
        model = Resampler(STEP)
        model.push(0, [0, 1])
        model.push(3, [3])
    elif name == "cross_source_epoch":
        Resampler(STEP).push(0, [0], epoch=2)
    elif name == "linear_prevents_alias":
        low, high, distinct = alias_demo()
        require(not distinct or low != high, "antialias_filter_required")
    elif name == "ppm_count_is_integer_event":
        samples, _ = expected_rate_effect(48000, 20, 60)
        require(samples.denominator == 1, "expected_count_not_observed_integer")
    elif name == "mix_rate_with_phase":
        shifted = baseline[50][1] + 2
        wrong = 50 * (STEP + 2)
        require(shifted == wrong, "offset_not_rate")
    elif name == "new_ratio_changes_past":
        revised = run(MAIN, STEP, (103,), {50: F(49, 50)})[0]
        also_past = run(MAIN, F(49, 50), (103,))[0]
        require(revised[:51] == also_past[:51], "past_output_positions_immutable")


CASES = {
    "relabel_is_conversion": (241, "output_grid_requires_resampling"),
    "invert_step": (242, "source_positions_per_output_required"),
    "drop_closed_end": (243, "exact_supported_endpoint_required"),
    "round_target_index": (244, "retain_fractional_phase"),
    "missing_right_neighbor": (245, "both_neighbors_required"),
    "reset_at_block": (246, "preserve_output_phase_across_blocks"),
    "cut_as_flush_padding": (247, "no_unspecified_tail_samples"),
    "reanchor_rate_update": (248, "continuous_phase_required"),
    "skip_input_gap": (249, "contiguous_input_required"),
    "cross_source_epoch": (250, "same_source_epoch_required"),
    "linear_prevents_alias": (251, "antialias_filter_required"),
    "ppm_count_is_integer_event": (252, "expected_count_not_observed_integer"),
    "mix_rate_with_phase": (253, "offset_not_rate"),
    "new_ratio_changes_past": (254, "past_output_positions_immutable"),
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
