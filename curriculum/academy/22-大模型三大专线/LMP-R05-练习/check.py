from fractions import Fraction

# Reference ? explicitly unknown. Predictions cover all three slots.
truth = ["101", "0??", "1??", "01?", "???"]
a = ["010", "000", "100", "010", "111"]
b = ["101", "100", "000", "110", "000"]


def assess(ref, pred):
    if len(ref) != len(pred) or any(len(r) != 3 or set(r) - {"0", "1", "?"} for r in ref):
        raise ValueError("reference")
    if any(len(p) != 3 or set(p) - {"0", "1"} for p in pred):
        raise ValueError("prediction")
    grid = [[None if x == "?" else int(x == y) for x, y in zip(r, p)]
            for r, p in zip(ref, pred)]
    rows = [[v for v in row if v is not None] for row in grid]
    cols = [[v for v in col if v is not None] for col in zip(*grid)]
    complete = [row for row in rows if len(row) == 3]
    cells = [v for row in rows for v in row]
    def ratio(n, d):
        return Fraction(n,d) if d else None
    def macro(groups):
        scores = [Fraction(sum(group),len(group)) for group in groups if group]
        return ratio(sum(scores),len(scores))
    return (ratio(sum(cells),len(cells)), macro(rows), macro(cols),
            ratio(sum(all(r) for r in complete),len(complete)))


def check(actual, expected):
    if actual != expected:
        raise RuntimeError((actual,expected))


def show(label, result):
    print(label, *("NA" if x is None else f"{x.numerator}/{x.denominator}" for x in result))


left,right = assess(truth,a),assess(truth,b)
check(left,(Fraction(4,7),Fraction(3,4),Fraction(5,12),Fraction(0)))
check(right,(Fraction(4,7),Fraction(3,8),Fraction(3,4),Fraction(1)))
show("A",left); show("B",right)
check(assess(truth[:-1]+["???"], a[:-1]+["000"]),left)
print("unknown-row-neutral ok")
check(assess(["1??"],["100"]), (Fraction(1), Fraction(1), Fraction(1), None))
check(assess(["???"],["100"]), (None, None, None, None))
show("no-complete",assess(["1??"],["100"]))
show("no-labels",assess(["???"],["100"]))
for r,p in [(truth,a[:-1]), (truth,["?01",*a[1:]])]:
    try:
        assess(r,p)
    except ValueError:
        print("invalid rejected")
    else:
        raise RuntimeError("missing prediction not rejected")
