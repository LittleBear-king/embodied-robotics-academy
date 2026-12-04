"""Entirely fictional counters, cells, and external cost baselines."""
import argparse
import json
from fractions import Fraction
from itertools import product

A = (2, 2, 6, 6)
B = (6, 6, 2, 2)
FIRST = (0, 1)
CROSS = (0, 2)
ROWS = (("steady", 10, 100, 102, 104), ("burst", 20, 200, 205, 214))


def normalize(raw, enabled, running):
    if min(raw, enabled, running) < 0 or running > enabled:
        return "invalid", None
    if enabled == 0:
        return ("invalid" if raw else "not-enabled"), None
    if running == 0:
        return ("invalid" if raw else "not-running"), None
    if running == enabled:
        return "fully-counted", Fraction(raw)
    return "estimate", Fraction(raw * enabled, running)


def reading(series, cells):
    if len(set(cells)) != len(cells) or any(i < 0 or i >= len(series) for i in cells):
        raise ValueError("invalid cell identity")
    return sum(series[i] for i in cells), len(series), len(cells)


def require(condition, label):
    if not condition:
        raise SystemExit(label)


def report():
    examples = {
        name: normalize(*reading(data, cells))
        for name, data, cells in (
            ("first_A", A, FIRST), ("first_B", B, FIRST),
            ("cross_A", A, CROSS), ("cross_B", B, CROSS),
            ("full_A", A, range(4)), ("full_B", B, range(4)),
        )
    }
    require(examples == {"first_A": ("estimate", 8), "first_B": ("estimate", 24),
                         "cross_A": ("estimate", 16), "cross_B": ("estimate", 16),
                         "full_A": ("fully-counted", 16), "full_B": ("fully-counted", 16)},
            "goldens")
    require(normalize(0, 4, 0) == ("not-running", None)
            and normalize(0, 4, 4) == ("fully-counted", 0)
            and normalize(0, 4, 2) == ("estimate", 0), "zero distinctions")
    require(normalize(0, 0, 0) == ("not-enabled", None)
            and normalize(1, 4, 0) == ("invalid", None)
            and normalize(2, 3, 4) == ("invalid", None), "invalid coverage")
    overhead = {tag: {"work": work, "min_minus_base": small - base,
                      "wide_minus_base": wide - base,
                      "wide_minus_min": wide - small}
                for tag, work, base, small, wide in ROWS}
    require(overhead == {"steady": {"work": 10, "min_minus_base": 2, "wide_minus_base": 4,
                                    "wide_minus_min": 2},
                         "burst": {"work": 20, "min_minus_base": 5, "wide_minus_base": 14,
                                   "wide_minus_min": 9}}, "external budget")
    try:
        reading(A, (0, 0))
    except ValueError:
        pass
    else:
        raise SystemExit("duplicate cell admitted")
    grid, estimate_exact = 0, 0
    for sequence in product(range(3), repeat=4):
        for mask in range(1, 16):
            kept = [i for i, on in enumerate(f"{mask:04b}") if on == "1"]
            skipped = [i for i in range(4) if i not in kept]
            mode, projected = normalize(*reading(sequence, kept))
            observed_sum = sum(sequence[i] for i in kept)
            hidden_sum = sum(sequence[i] for i in skipped)
            expected_equal = (len(skipped) * observed_sum == len(kept) * hidden_sum)
            require((projected == sum(sequence)) == expected_equal, "independent grid")
            require(mode == ("fully-counted" if mask == 15 else "estimate"), "modes")
            grid += 1
            estimate_exact += expected_equal
    require((grid, estimate_exact) == (1215, 267), "grid totals")
    return {"cases": {k: (label, str(value)) for k, (label, value) in examples.items()},
            "grid": grid, "exact_cells": estimate_exact, "overhead": overhead, "checks": 6}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
