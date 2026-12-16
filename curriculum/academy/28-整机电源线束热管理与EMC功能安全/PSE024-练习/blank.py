"""Fictional handwritten caption allocation between fixed page headings."""
from itertools import product
import json


def exhaustive(caps, total):
    valid = [max(v, default=0)
             for v in product(*(range(c + 1) for c in caps))
             if sum(v) == total]
    return min(valid, default=None)


def by_capacity(caps, total):
    return next((peak for peak in range(max(caps, default=0) + 1)
                 if sum(min(peak, room) for room in caps) >= total), None)


def main():
    tests = (
        ("three_boxes", (2, 3, 4), 6, 2),
        ("bottleneck", (1, 1, 8), 6, 4),
        ("none", (1, 1), 3, None),
        ("zero", (2, 1), 0, 0),
        ("empty_zero", (), 0, 0),
        ("empty_positive", (), 1, None),
        ("boxed", (0, 4, 4), 5, 3),
    )
    result = {}
    for name, caps, total, expected in tests:
        if exhaustive(caps, total) != expected or by_capacity(caps, total) != expected:
            raise RuntimeError(name)
        result[name] = expected
    count = 0
    for caps in product(range(4), repeat=3):
        for total in range(11):
            if exhaustive(caps, total) != by_capacity(caps, total):
                raise RuntimeError((caps, total))
            count += 1
    print(json.dumps({"examples": result, "finite_crosscheck": count}, sort_keys=True))


if __name__ == "__main__":
    main()
