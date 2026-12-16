"""Exact fictional affine paper-score evidence; no external inputs."""
from fractions import Fraction as Q
from itertools import product


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def ranges(*boxes):
    if any(lo > hi for lo, hi in boxes):
        raise ValueError("reversed closed interval")
    return boxes


def score(model, point):
    p, q, a, e = model
    b, u, v = point
    return p + a*b + u, q + e*b + v


def diff(model, point):
    x, y = score(model, point)
    return x - y


def analytic(model, boxes):
    p, q, a, e = model
    (bl, bh), (ul, uh), (vl, vh) = ranges(*boxes)
    k = a - e
    left, right = (bl, bh) if k >= 0 else (bh, bl)
    result = (p - q + k*left + ul - vh, p - q + k*right + uh - vl)
    return result, ((left, ul, vh), (right, uh, vl))


def corner_records(model, boxes):
    return [(point, *score(model, point)) for point in product(*ranges(*boxes))]


def oracle(records):
    ds = [capacity - demand for _, capacity, demand in records]
    return min(ds), max(ds)


def separate(records):
    c, d = zip(*((capacity, demand) for _, capacity, demand in records))
    return min(c)-max(d), max(c)-min(d)


def classify(bounds, h):
    lo, hi = bounds
    return "all" if lo > h else ("none" if hi <= h else "mixed")


def verify(model, boxes):
    values, witnesses = analytic(model, boxes)
    records = corner_records(model, boxes)
    require(values == oracle(records), f"extrema mismatch: {model} {boxes}")
    for claimed, witness in zip(values, witnesses):
        require(all(lo <= x <= hi for x, (lo, hi) in zip(witness, boxes)),
                "witness outside box")
        require(diff(model, witness) == claimed, "false joint witness")
    outer = separate(records)
    lo, hi = values
    require(outer[0] <= lo <= hi <= outer[1], "not an outer envelope")
    _, _, a, e = model
    bl, bh = boxes[0]
    require((outer[1] - outer[0]) - (hi - lo) ==
            (abs(a) + abs(e) - abs(a-e)) * (bh-bl), "width identity")
    for h in (lo-Q(1, 3), lo, (lo+hi)/2, hi, hi+Q(1, 3)):
        flags = [cap - need > h for _, cap, need in records]
        expected = "all" if all(flags) else ("mixed" if any(flags) else "none")
        require(classify(values, h) == expected, "threshold branch")
    return values, outer


def main():
    halves = (-Q(1, 2), Q(1, 2))
    boxes = ((Q(-2), Q(2)), halves, halves)
    base = (12, 10, 1, 1)
    bounded, outer = verify(base, boxes)
    require((bounded, outer) == ((1, 3), (-3, 7)), "fixed shared case")
    rec = corner_records(base, boxes)
    require(not any(cap-need == outer[0] for _, cap, need in rec), "invented joint corner")
    require(verify((12, 10, 2, 1), boxes)[0] == (-1, 5), "partial cancellation")
    require(verify((12, 10, 1, -1), boxes)[0] == (-3, 7), "opposite signs")
    bounds, _ = verify((4, 3, -2, 1), ((Q(0), Q(1)), (Q(0), Q(1, 3)), (Q(0), Q(1, 2))))
    require(bounds == (-Q(5, 2), Q(4, 3)), "negative coefficient/asymmetric residual")
    require([classify(bounded, h) for h in (0, 1, 3)] == ["all", "mixed", "none"],
            "strict fixed boundaries")
    try:
        analytic(base, ((Q(1), Q(0)), halves, halves))
    except ValueError as exc:
        require(str(exc) == "reversed closed interval", "unexpected rejection")
    else:
        raise RuntimeError("missing rejection of reversed range")
    print("fixed shared=[1,3] separate=[-3,7]; strict thresholds 0/1/3=all/mixed/none")
    choice = ((Q(-2), Q(2)), (Q(0), Q(0)), (-Q(1, 3), Q(1, 4)), (Q(0), Q(1)))
    count = 0
    for a, e in product(range(-2, 3), repeat=2):
        for box in product(choice, repeat=3):
            verify((12, 10, a, e), box)
            count += 1
    require(count == 1600, "case count")
    print(f"offline affine boxes={count}; endpoint witnesses, widths, and threshold branches checked")
    print("negative controls: pair misjoin, strict equality, sign/asymmetry, reversed interval")


if __name__ == "__main__":
    main()
