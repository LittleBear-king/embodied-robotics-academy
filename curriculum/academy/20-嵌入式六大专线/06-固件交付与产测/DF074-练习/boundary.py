"""Synthetic closed intervals on an integer grid; never performs measurements."""
from collections import Counter


def classify(low, high, lo, hi, compatible=True):
    if (compatible is not True or
            any(type(x) is not int for x in (low, high, lo, hi)) or
            low > high or lo > hi):
        return "invalid"
    if low <= lo and hi <= high:
        return "pass"
    if hi < low or lo > high:
        return "fail"
    return "review"


def tally(plan, rows):
    """Return (planned, pass, fail, review, invalid, missing)."""
    keys = set(plan)
    states = ("pass", "fail", "review", "invalid")
    if (len(keys) != len(plan) or rows.keys() - keys or
            any(s not in states for s in rows.values())):
        raise ValueError("invalid identity or provided state")
    n = Counter(rows.values())
    return (len(plan), *(n[s] for s in states), len(plan) - len(rows))
