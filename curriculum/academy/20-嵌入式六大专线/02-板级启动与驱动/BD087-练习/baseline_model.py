"""Synthetic resource geometry and tick model, no external inputs or devices."""
from collections import defaultdict

def ranges(intervals):
    if type(intervals) is not tuple:
        raise ValueError("immutable tuple required")
    for span in intervals:
        if type(span) is not tuple or len(span) != 2:
            raise ValueError("pair required")
        a, b = span
        if type(a) is not int or type(b) is not int or not 0 <= a < b <= 64:
            raise ValueError("invalid synthetic span")
    return intervals

def occupancy(intervals):
    ordered = sorted(ranges(intervals))
    if not ordered:
        return (0, 0, 0)
    start = low = ordered[0][0]
    end = ordered[0][1]
    count = 0
    for a, b in ordered[1:]:
        if a <= end:
            end = max(end, b)
        else:
            count += end - start
            start, end = a, b
    count += end - start
    span = end - low
    return (count, span, span - count)

def dynamic_peak(windows):
    if type(windows) is not tuple:
        raise ValueError("immutable tuple required")
    moves = defaultdict(int)
    for row in windows:
        if type(row) is not tuple or len(row) != 3:
            raise ValueError("triple required")
        a, b, size = row
        ranges(((a,b),))
        if type(size) is not int or not 0 < size <= 64:
            raise ValueError("invalid synthetic weight")
        moves[a] += size
        moves[b] -= size
    current = peak = 0
    for t in sorted(moves):
        current += moves[t]
        peak = max(peak, current)
    return peak

def total_peak(static, dynamic, relation):
    if (type(static) is not int or type(dynamic) is not int or static < 0
            or dynamic < 0 or relation not in ("disjoint", "included", "unknown")):
        raise ValueError("invalid synthetic composition")
    if relation == "unknown":
        return None
    if relation == "included":
        if dynamic > static:
            raise ValueError("incompatible pool claim")
        return static
    return static + dynamic
