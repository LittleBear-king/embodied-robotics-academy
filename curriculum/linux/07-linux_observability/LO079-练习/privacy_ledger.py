import argparse
from itertools import product


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def classify(start, end, linked, compatible, threshold):
    if end is None or not linked or not compatible:
        return "unknown"
    lower = end[0] - start[1]
    upper = end[1] - start[0]
    if upper <= threshold:
        return "timely"
    if lower > threshold:
        return "late"
    return "unknown"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    cards = [
        ((0, 1), (3, 4), True, True),
        ((2, 3), (9, 10), True, True),
        ((1, 2), (5, 6), True, True),
        ((0, 1), None, True, True),
        ((0, 1), (3, 4), False, True),
        ((0, 1), (3, 4), True, False),
        ((2, 3), (8, 9), True, True),
    ]
    observed = [classify(*row, 5) for row in cards]
    require(observed == ["timely", "late", "timely"] + ["unknown"] * 4,
            "three-layer contract mismatch")

    pairs = [(lo, hi) for lo in range(4) for hi in range(lo, 4)]
    grid = 0
    for start, end, threshold in product(pairs, pairs, range(3)):
        truth = {t - s <= threshold
                 for t, s in product(range(end[0], end[1] + 1),
                                     range(start[0], start[1] + 1))}
        reference = "unknown" if len(truth) > 1 else "timely" if True in truth else "late"
        require(reference == classify(start, end, True, True, threshold), "interval mismatch")
        grid += 1
    worlds = [v for v in product(range(2), repeat=8) if sum(v) == 3 and sum(v[:7]) == 2]
    require(len(worlds) == 21 and {v[-1] for v in worlds} == {1}, "release counterexample mismatch")
    require(3 - 2 == 1 and 8 - 7 == 1, "nested release premise mismatch")
    require(grid == 300, "coverage mismatch")
    report = dict(total=len(cards), timely=observed.count("timely"),
                  late=observed.count("late"), unknown=observed.count("unknown"),
                  interval_checks=grid, nested_worlds=len(worlds), release="hold")
    require(set(report) == {"total", "timely", "late", "unknown", "interval_checks",
                            "nested_worlds", "release"}, "unexpected export fields")
    require(sum(report[k] for k in ("timely", "late", "unknown")) == report["total"],
            "denominator mismatch")
    print(" ".join(f"{key}={value}" for key, value in report.items()))


if __name__ == "__main__":
    main()

