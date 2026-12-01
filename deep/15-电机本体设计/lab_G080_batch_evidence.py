"""Synthetic group imbalance and secondary observation coverage; no equipment or actual data."""
from collections import defaultdict
from fractions import Fraction as F
from statistics import mean

# Repeated observations per specimen, not different specimens.
RUNS = [
    ("L", "A", "L-A1", (8, 10)),
    ("L", "B", "L-B1", (7, 9)),
    ("L", "B", "L-B2", (6, 10)),
    ("L", "B", "L-B3", (8, 8)),
    ("H", "A", "H-A1", (4, 6)),
    ("H", "A", "H-A2", (3, 7)),
    ("H", "A", "H-A3", (5, 5)),
    ("H", "B", "H-B1", (3, 5)),
]


def review(runs):
    by_batch, by_candidate = defaultdict(list), defaultdict(list)
    seen = set()
    for batch, name, specimen, observations in runs:
        if specimen in seen:
            raise ValueError("duplicate specimen")
        seen.add(specimen)
        point = mean(F(v) for v in observations)
        by_batch[batch, name].append(point)
        by_candidate[name].append(point)
    per_batch = {key: mean(vals) for key, vals in by_batch.items()}
    contrasts = {batch: per_batch[batch, "A"] - per_batch[batch, "B"]
                 for batch, _ in per_batch}
    pooled = mean(by_candidate["A"]) - mean(by_candidate["B"])
    return contrasts, pooled, mean(contrasts.values())


def summarize_secondary(windows):
    if any(v not in ("seen", "not_seen", "unknown") for v in windows):
        raise ValueError("unrecognized observation status")
    return tuple(windows.count(s) for s in ("seen", "not_seen", "unknown"))


def verify():
    contrasts, pooled, standardized = review(RUNS)
    # Independently prescribed center/count arithmetic, no review/means involved.
    assert pooled == F(9 + 5 * 3 - (8 * 3 + 4), 4) == -1
    assert standardized == F((9 - 8) + (5 - 4), 2) == 1
    assert contrasts == {"L": 1, "H": 1}
    assert review(RUNS[::-1]) == (contrasts, pooled, standardized)
    assert summarize_secondary(("not_seen", "not_seen", "unknown", "unknown")) == (0, 2, 2)
    assert summarize_secondary(("not_seen", "not_seen")) != (0, 4, 0)
    assert summarize_secondary(("seen", "not_seen", "unknown", "unknown")) == (1, 1, 2)
    print("within:", contrasts, "pooled:", pooled, "batch balanced:", standardized)
    print("secondary: 0 observed events / 2 observed opportunities; 2 unknown")
    print("PASS: independent arithmetic, order invariance, and unknown coverage not zeros")
    print("Synthetic paper examples only; no actual population, measurements or test claim.")


if __name__ == "__main__":
    verify()
