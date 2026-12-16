"""Synthetic worksheet iteration, no device model, input, or I/O."""
from fractions import Fraction as Q
import json


def direct(x, target, retain, count):
    if not 0 <= retain <= 1 or count < 0:
        raise ValueError("worksheet inputs outside declared model")
    values = [x]
    for _ in range(count):
        x = retain * x + (1 - retain) * target
        values.append(x)
    return values


def closed(x, target, retain, count):
    return [target + (x - target) * retain**i for i in range(count + 1)]


def earliest(values, target, width):
    return next((i for i, x in enumerate(values) if abs(x-target) <= width), None)


def main():
    cases = (
        ("ordinary", 0, 8, Q(1, 2), 5, 1, 3),
        ("exact_boundary", 0, 8, Q(1, 2), 5, 2, 2),
        ("from_above", 16, 8, Q(1, 2), 5, 1, 3),
        ("already", 8, 8, Q(1, 2), 5, 0, 0),
        ("not_seen", 0, 8, Q(1, 2), 2, 1, None),
        ("no_change", 0, 8, Q(1), 20, 1, None),
        ("single_step", 0, 8, Q(0), 5, 0, 1),
        ("exact_only", 0, 8, Q(1, 2), 5, 0, None),
    )
    report = {}
    for name, x, goal, r, n, w, expected in cases:
        a, b = direct(Q(x), Q(goal), r, n), closed(Q(x), Q(goal), r, n)
        if a != b or earliest(a, goal, w) != expected:
            raise RuntimeError(name)
        report[name] = {"entry": expected, "values": list(map(str, a))}
    for r, n in ((Q(-1, 2), 3), (Q(3, 2), 3), (Q(1, 2), -1)):
        try:
            direct(Q(0), Q(8), r, n)
        except ValueError:
            continue
        raise RuntimeError("model boundary accepted invalid input")
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
