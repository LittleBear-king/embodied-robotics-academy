import argparse
from itertools import product


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def classify(bounds, window, identity, agrees):
    if not identity or bounds is None or not (window[0] <= bounds[0] and bounds[1] < window[1]):
        return "unknown"
    return "bound" if agrees else "conflict"


def bind(card, manifest):
    instance, generation, bounds, observed, claim, metric = card
    options = [v for k, g, *v in manifest if (k, g) == (instance, generation)]
    if len(options) != 1:
        return ("conflict" if len(options) > 1 else "unknown"), None
    start, stop, artifact, profile, schema = options[0]
    result = classify(bounds, (start, stop), True, claim in (artifact, None))
    return result, (artifact, profile, schema) if result == "bound" else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    manifest = (
        (0, 1, 0, 10, "A", "c1", 1), (0, 2, 10, 20, "B", "c2", 2),
        (1, 1, 6, 14, "A", "c1", 1), (0, 3, 20, 30, "A", "c3", 1),
    )
    rows = (
        (0, 1, (8,9), 16, None, 9), (0, 2, (11,12), 15, None, 4),
        (1, 1, (11,13), 16, None, 7), (0, 3, (21,22), 25, None, 5),
        (0, None, (12,12), 15, None, 3), (0, 1, (9,10), 12, None, 6),
        (0, 2, (11,13), 14, "A", 1), (0, 3, (20,20), 21, None, 6),
        (0, 2, None, 18, None, 4),
    )
    evaluated = [bind(row, manifest) for row in rows]
    expected = ["bound"] * 4 + ["unknown", "unknown", "conflict", "bound", "unknown"]
    check([x[0] for x in evaluated] == expected, "fixture status mismatch")
    valid = [(bundle[0], row[3], row[-1]) for row, (status, bundle) in zip(rows, evaluated) if status == "bound"]
    correct = tuple(sum(a == k for a, _, _ in valid) for k in "AB")
    good_sums = tuple(sum(val for a, _, val in valid if a == k) for k in "AB")
    wrong = [("B" if 10 <= obs < 20 else "A", val) for _, obs, val in valid]
    wrong_counts = tuple(sum(a == k for a, _ in wrong) for k in "AB")
    wrong_sums = tuple(sum(val for a, val in wrong if a == k) for k in "AB")
    check((correct, good_sums, wrong_counts, wrong_sums) ==
          ((4,1),(27,4),(2,3),(11,20)), "attribution inversion mismatch")
    early = tuple((a, g, t, 9, c, m) for a, g, t, o, c, m in rows)
    check([bind(row, manifest) for row in early] == evaluated, "observation time leak")
    edge = (0, 3, (30,30), 21, None, 6)
    check(bind(edge, manifest)[0] == "unknown", "right-edge inclusion")
    check(bind(rows[0], manifest+(manifest[0],))[0] == "conflict", "duplicate authority")
    windows = [(a,b) for a in range(4) for b in range(a+1,4)]
    intervals = [(a,b) for a in range(4) for b in range(a,4)]
    grid = 0
    for w, ev, identity, agrees in product(windows, intervals, (False,True), (False,True)):
        possible = set(range(ev[0],ev[1]+1))
        ref = "unknown" if not identity or possible-set(range(*w)) else ("bound" if agrees else "conflict")
        check(ref == classify(ev, w, identity, agrees), "grid reference mismatch")
        grid += 1
    check(grid == 240, "coverage mismatch")
    print(f"contract=LO085-v1 cards=9 bound=5 unknown=3 conflict=1 correct=4/1 incorrect=2/3 "
          f"true_sums=27/4 incorrect_sums=11/20 grid={grid} mutation_checks=3")


if __name__ == "__main__":
    main()

