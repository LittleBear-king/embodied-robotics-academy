"""Static classroom labels for paper silhouettes, no external data."""
import hashlib
import json
from collections import Counter
from fractions import Fraction
from itertools import product

ROWS = (("A1", "A", "dev", 1, "B"), ("A2", "A", "dev", 4, "R"),
        ("B1", "B", "dev", 2, "B"), ("B2", "B", "dev", 5, "R"),
        ("C1", "C", "hold", 0, "B"), ("C2", "C", "hold", 3, "R"),
        ("D1", "D", "hold", 2, "R"), ("D2", "D", "hold", 4, "R"),
        ("E1", "E", "hold", 3, "B"), ("E2", "E", "hold", 5, "R"))


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def split(rows):
    keys = set()
    groups = {}
    dev, hold = [], []
    for key, group, part, x, label in rows:
        if key in keys or part not in ("dev", "hold") or label not in ("R", "B"):
            raise ValueError("invalid paper key, section, or label")
        if group in groups and groups[group] != part:
            raise ValueError("template crosses sections")
        keys.add(key)
        groups[group] = part
        (dev if part == "dev" else hold).append((x, label))
    if not dev or not hold:
        raise ValueError("missing development or hold section")
    return dev, hold


def predict(x, threshold):
    return "R" if x >= threshold else "B"


def matrix(cards, threshold):
    tab = Counter((label, predict(x, threshold)) for x, label in cards)
    return tuple(tab[(a, b)] for a in ("R", "B") for b in ("R", "B"))


def histogram_matrix(cards, threshold):
    red = Counter(x for x, label in cards if label == "R")
    blue = Counter(x for x, label in cards if label == "B")
    red_right = sum(n for x, n in sorted(red.items()) if threshold <= x)
    blue_left = sum(n for x, n in sorted(blue.items()) if x < threshold)
    return red_right, sum(red.values()) - red_right, sum(blue.values()) - blue_left, blue_left


def grade(dev, threshold):
    return sum(predict(x, threshold) == label for x, label in dev)


def choose(dev, options):
    return min(options, key=lambda t: (-grade(dev, t), t))


def metrics(table):
    rr, rb, br, bb = table
    accuracy = Fraction(rr + bb, sum(table))
    balanced = None
    if rr + rb and br + bb:
        balanced = (Fraction(rr, rr + rb) + Fraction(bb, br + bb)) / 2
    return accuracy, balanced


def digest(value):
    encoding = json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoding).hexdigest()


def main():
    dev, hold = split(ROWS)
    options = (2, 3, 4, 5)
    scores = tuple(grade(dev, t) for t in options)
    threshold = choose(dev, options)
    require(scores == (3, 4, 4, 3) and threshold == 3, "paper selection")
    observed = matrix(hold, threshold)
    require(observed == (3, 1, 1, 1), "paper confusion matrix")
    require(metrics(observed) == (Fraction(2, 3), Fraction(5, 8)), "paper score")
    always_red = histogram_matrix(hold, 0)
    require(always_red == (4, 0, 2, 0), "nonsymmetric baseline")
    require(metrics(always_red) == (Fraction(2, 3), Fraction(1, 2)), "baseline score")
    require(metrics(matrix(((3, "R"), (4, "R")), 3)) == (1, None), "missing class")
    edits = tuple((*row[:-1], "R" if row[-1] == "B" else "B")
                  if row[2] == "hold" else row for row in ROWS)
    d2, h2 = split(edits)
    require(choose(d2, options) == 3 and sum(matrix(h2, 3)[::3]) == 2, "hold answer control")
    changed_dev = [(3, label) if (x, label) == (2, "B") else (x, label)
                   for x, label in dev]
    require(choose(changed_dev, options) == 4, "development answer control")
    for bad in (ROWS + (ROWS[0],), ROWS[:4],
                ROWS[:-1] + (("E2", "A", "hold", 5, "R"),),
                ROWS[:-1] + (("E2", "E", "unknown", 5, "R"),)):
        try:
            split(bad)
        except ValueError:
            continue
        raise RuntimeError("invalid paper split accepted")

    def manifest_digest(rows):
        return digest(sorted(rows))

    normalized = manifest_digest(ROWS)
    require(normalized == manifest_digest(ROWS[::-1]), "input order canonicalization")
    renamed = ROWS[:-2] + tuple((k, "F", p, x, y) for k, g, p, x, y in ROWS[-2:])
    require(split(renamed) == (dev, hold) and normalized != manifest_digest(renamed),
            "input identity versus behavior")
    report = (options, "\u003e=", "smallest-on-tie", scores, threshold,
              tuple((k, predict(x, threshold)) for k, g, p, x, y in sorted(ROWS)
                    if p == "hold"), observed, always_red)
    compared = 0
    for cards in product(tuple(product(range(3), ("R", "B"))), repeat=4):
        for t in range(3):
            first = matrix(cards, t)
            require(first == histogram_matrix(cards, t), ("matrix", cards, t))
            require(grade(cards, t) == first[0] + first[3], ("accuracy", cards, t))
            compared += 1
    print("PAPER threshold=3 confusion=3,1,1,1 accuracy=2/3 balanced=5/8")
    print(f"PASS check_pairs={compared} input_sha256={normalized} report_sha256={digest(report)}")


if __name__ == "__main__":
    main()
