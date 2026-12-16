from fractions import Fraction as F
from itertools import permutations

CAL = {
    "narrow": (-4, -2, 0, 2, 4),
    "covered": (-8, -4, 0, 4, 8),
    "outlier": (-8, -4, 0, 4, 20),
}
HOLD = {"center": (-2, -1, 0, 1, 2), "edge": (-9, -7, 7, 9)}


def need(condition, label):
    if not condition:
        raise ValueError(label)


def fit(rows):
    need(bool(rows), "empty calibration")
    t = max(map(abs, rows))
    need(t > 0, "zero calibration")
    return F(t, 3)


def predict(x, s):
    raw = round(F(x) / s)
    return min(3, max(-3, raw)), abs(raw) > 3


def independently(x, s):
    ranked = sorted(range(-3, 4), key=lambda i: (abs(x - i * s), i % 2))
    return ranked[0]


def audit(rows, s):
    errors = []
    beyond = sat = 0
    for x in rows:
        q, clipped = predict(x, s)
        need(q == independently(x, s), "nearest-grid check")
        errors.append(abs(x - q * s))
        beyond += abs(x) > 3 * s
        sat += clipped
    return F(sum(errors), len(errors)), max(errors), beyond, sat


def main():
    expected = {
        "narrow": ((F(2, 5), F(2, 3), 0, 0), (F(4), F(5), 4, 4)),
        "covered": ((F(2, 3), F(1), 0, 0), (F(1), F(1), 2, 0)),
        "outlier": ((F(6, 5), F(2), 0, 0), (F(4, 3), F(7, 3), 0, 0)),
    }
    count = 0
    for name, rows in CAL.items():
        s = fit(rows)
        for perm in permutations(rows):
            need(fit(perm) == s, "order")
            count += 1
        observed = tuple(audit(values, s) for values in HOLD.values())
        need(observed == expected[name], f"{name}: {observed}")
        for i in range(-120, 121):
            x = F(i, 12)
            need(predict(x, s)[0] == independently(x, s), "grid")
        for group, row in zip(HOLD, observed):
            print(name, group, s, *(str(field) for field in row))
    for bad, reason in [((), "empty calibration"), ((0, 0), "zero calibration")]:
        try:
            fit(bad)
        except ValueError as exc:
            need(str(exc) == reason, "wrong reason")
        else:
            raise ValueError("bad fit accepted")
    need(predict(F(9), F(8, 3)) == (3, False), "beyond not clipped")
    need(predict(F(28, 3), F(8, 3)) == (3, True), "boundary tie clipped")
    need(predict(F(-28, 3), F(8, 3)) == (-3, True), "negative tie clipped")
    print(f"checked {count} permutations, 723 rational probes, 6 metric rows, 5 controls")


if __name__ == "__main__":
    main()
