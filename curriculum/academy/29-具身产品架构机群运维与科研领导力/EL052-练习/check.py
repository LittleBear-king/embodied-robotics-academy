from collections import Counter
from fractions import Fraction

def counts(cards):
    seen = set()
    tab = Counter()
    for key, group, eligible, outcome in cards:
        if key in seen or eligible not in ("yes", "no", "?") or outcome not in ("yes", "no", "?"):
            raise ValueError("invalid card")
        seen.add(key)
        if eligible == "yes":
            tab[group, outcome] += 1
    return tab

def fixture(groups):
    return [(f"{g}-{i}", g, "yes", "yes" if i < s else "no")
            for g, (s, n) in enumerate(groups) for i in range(n)]

def measure(tab, group=None):
    c = Counter()
    for (g, outcome), n in tab.items():
        if group is None or group == g:
            c[outcome] += n
    s, f, m = (c[x] for x in ("yes", "no", "?"))
    n = s + f + m
    return (Fraction(s, s + f) if s + f else None,
            (Fraction(s, n), Fraction(s + m, n)) if n else None)

def equal_weight(tab):
    values = [measure(tab, g)[0] for g in (0, 1)]
    if None in values:
        raise ValueError("no common support")
    return sum(values) / 2

def require(condition):
    if not condition:
        raise AssertionError("unexpected calculation")

def reject(fn, label):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == label)
        return
    raise AssertionError("negative control accepted")

def run():
    a = counts(fixture([(1, 10), (72, 90)]))
    b = counts(fixture([(27, 90), (9, 10)]))
    require(all(measure(a, g)[0] < measure(b, g)[0] for g in (0, 1)))
    require((measure(a)[0], measure(b)[0]) == (Fraction(73, 100), Fraction(36, 100)))
    require((equal_weight(a), equal_weight(b)) == (Fraction(45, 100), Fraction(60, 100)))
    partial = counts(fixture([(5, 9)]) + [(f"missing-{i}", 0, "yes", "?") for i in range(3)] +
                     [("excluded", 0, "no", "yes"), ("unclear", 0, "?", "yes")])
    require(measure(partial) == (Fraction(5, 9), (Fraction(5, 12), Fraction(8, 12))))
    require(measure(Counter()) == (None, None))
    require(measure(counts([("x", 0, "yes", "?")])) == (None, (Fraction(0), Fraction(1))))
    reject(lambda: equal_weight(partial), "no common support")
    reject(lambda: counts([("x", 0, "yes", "no")] * 2), "invalid card")
    reject(lambda: counts([("x", 0, "yes", "maybe")]), "invalid card")
    print("actual: 73/100, 36/100")
    print("equal weight: 9/20, 3/5")
    print("observed: 5/9; bounds: 5/12 to 2/3")
    print("nine checks passed")

if __name__ == "__main__":
    run()
