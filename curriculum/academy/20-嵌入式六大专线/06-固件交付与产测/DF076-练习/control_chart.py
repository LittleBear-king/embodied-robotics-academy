"""Deterministic offline teaching reference; no monitoring or I/O."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Limits:
    lower_mean: F
    upper_mean: F
    lower_range: F
    upper_range: F


def stats(pair):
    if len(pair) != 2 or any(type(x) is not int for x in pair):
        raise ValueError("need exactly two integer observations")
    a, b = pair
    return F(a + b, 2), abs(a - b)


def build(baseline):
    if len(baseline) < 2:
        raise ValueError("needs at least two teaching subgroups")
    means, spans = zip(*(stats(pair) for pair in baseline))
    center = sum(means) / len(means)
    avg_range = F(sum(spans), len(spans))
    if avg_range == 0:
        raise ValueError("zero average range; investigate evidence")
    half_width = F(1880, 1000) * avg_range
    return Limits(center - half_width, center + half_width,
                  F(0), F(3267, 1000) * avg_range)


def signals(limits, pair):
    m, r = stats(pair)
    return (m < limits.lower_mean or m > limits.upper_mean,
            r < limits.lower_range or r > limits.upper_range)


def ewma(initial, weight, data):
    if not isinstance(weight, F) or not 0 < weight <= 1:
        raise ValueError("weight must be an exact Fraction in (0, 1]")
    prior, path = F(initial), []
    for x in data:
        prior = weight * x + (1 - weight) * prior
        path.append(prior)
    return tuple(path)
