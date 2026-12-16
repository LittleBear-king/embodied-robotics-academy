from fractions import Fraction as F
from itertools import permutations

CAP = {"fine": 2, "wide": 12}
PAPER = ({"fine": -2, "wide": -12}, {"fine": -1, "wide": -4},
         {"fine": 1, "wide": 4}, {"fine": 3, "wide": 12})


def need(test, label):
    if not test:
        raise ValueError(label)


def audit(rows, order, cap):
    need(len(order) == len(set(order)) and set(order) == set(CAP), "bad axis")
    need(set(cap) == set(order) and all(v > 0 for v in cap.values()), "bad cap")
    need(all(set(row) == set(order) for row in rows), "bad row")
    result = []
    for row in rows:
        for key in order:
            x, t = row[key], cap[key]
            y = min(t, max(-t, x))
            s = F(t, 3)
            q = round(F(y) / s)
            v = q*s
            need(abs(q) <= 3, "unexpected code overflow")
            result.append((key, x, y, q, v, y-x, v-y))
    return result


def tally(data, key):
    channel = [r for r in data if r[0] == key]
    return (sum(abs(r[4]-r[1]) for r in channel),
            sum(abs(r[5]) for r in channel),
            sum(abs(r[6]) for r in channel),
            sum(r[1] != r[2] for r in channel))


def main():
    cases = {"per-channel": CAP, "shared": {key: 12 for key in CAP}}
    expected = {"per-channel": ((F(5, 3), 1, F(2, 3), 1), (0, 0, 0, 0)),
                "shared": ((5, 0, 5, 0), (0, 0, 0, 0))}
    for name, cap in cases.items():
        result = audit(PAPER, tuple(CAP), cap)
        observed = tuple(tally(result, key) for key in CAP)
        need(observed == expected[name], f"{name}: {observed}")
        other = audit(PAPER, tuple(reversed(CAP)), cap)
        need(sorted(result) == sorted(other), "named axis reorder")
        for order in permutations(range(len(PAPER))):
            moved = audit(tuple(PAPER[i] for i in order), tuple(CAP), cap)
            need(sorted(moved) == sorted(result), "row shuffle")
        for key, vals in zip(CAP, observed):
            print(name, key, *(str(x) for x in vals))
    for key, t in CAP.items():
        other = next(k for k in CAP if k != key)
        s = F(t, 3)
        for i in range(-100, 101):
            x = F(i, 12)
            row = audit(({key: x, other: 0},), (key, other), CAP)[0]
            candidate = min(range(-3, 4), key=lambda k: (abs(x-k*s), k % 2))
            need(candidate == row[3], "independent grid")
            need(row[4]-x == row[5]+row[6], "signed decomposition")
    original = audit(PAPER, tuple(CAP), CAP)
    swapped = audit(PAPER, tuple(CAP), {"fine": 12, "wide": 2})
    need(tally(swapped, "wide") == (24, 24, 0, 4), "swapped cap witness")
    need(original[0][4] == -2 and swapped[0][4] == 0, "fine witness")
    for rows, order, cap, msg in [(PAPER, ("fine", "fine"), CAP, "bad axis"),
                                  (PAPER, tuple(CAP), {"fine": 0, "wide": 12}, "bad cap"),
                                  (({"fine": 1},), tuple(CAP), CAP, "bad row")]:
        try:
            audit(rows, order, cap)
        except ValueError as e:
            need(str(e) == msg, "wrong reason")
        else:
            raise ValueError("negative control accepted")
    print("402 rational witnesses; 48 row shuffles; 4 metric rows; 5 controls")


if __name__ == "__main__":
    main()
