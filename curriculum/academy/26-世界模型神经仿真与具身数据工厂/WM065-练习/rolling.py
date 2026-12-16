from fractions import Fraction as F

Y = (0, 1, 2, 4, 7, 8, 8, 9)
ORIGINS = (2, 3, 4, 5)
HORIZONS = (1, 2)
PAPER = {
    "hold": ((2, 5), (3, 4), (1, 1), (0, 1)),
    "cv": ((1, 3), (1, 0), (2, 5), (1, 1)),
}

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def verify_dependencies(origin, deps):
    # event step, first visible step
    for event, ready in deps:
        need(event <= origin, "future_event")
        need(ready <= origin, "late_value")

def score(kind, origins=ORIGINS):
    out = {}
    for o in origins:
        verify_dependencies(o, [(o - 1, o - 1), (o, o)])
        prefix = Y[:o + 1]
        for h in HORIZONS:
            key = (o, h, o + h)
            need(key not in out, "duplicate")
            pred = prefix[-1]
            if kind == "cv":
                pred += h * (prefix[-1] - prefix[-2])
            out[key] = abs(pred - Y[o + h])
    return out

def paired(a, b):
    need(a.keys() == b.keys(), "unpaired")
    return tuple(F(sum(a[k] - b[k] for k in a if k[1] == h),
                   sum(k[1] == h for k in a)) for h in HORIZONS)

def development_precedes(dev_origins, first_final):
    need(all(o + max(HORIZONS) < first_final for o in dev_origins), "boundary")

def reject(fn, expected):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == expected, "wrong rejection")
    else:
        raise ValueError("bad acceptance")

def main():
    a, b = score("hold"), score("cv")
    for kind, book in (("hold", a), ("cv", b)):
        paper_rows = tuple(tuple(book[(o, h, o + h)] for h in HORIZONS) for o in ORIGINS)
        need(paper_rows == PAPER[kind], "paper")
    av = tuple(F(sum(a[k] for k in a if k[1] == h), len(ORIGINS)) for h in HORIZONS)
    bv = tuple(F(sum(b[k] for k in b if k[1] == h), len(ORIGINS)) for h in HORIZONS)
    need(av == (F(3, 2), F(11, 4)) and bv == (F(5, 4), F(9, 4)), "horizon")
    need(paired(a, b) == tuple(x - y for x, y in zip(av, bv)) == (F(1, 4), F(1, 2)), "pairs")
    development_precedes((2,), 5)
    reject(lambda: development_precedes((2, 3), 5), "boundary")
    reject(lambda: verify_dependencies(2, [(3, 3)]), "future_event")
    reject(lambda: verify_dependencies(2, [(1, 3)]), "late_value")
    reject(lambda: paired(a, score("cv", (3, 4, 5))), "unpaired")
    reject(lambda: score("hold", (2, 2)), "duplicate")
    print("origins=2,3,4,5; score pairs=8; distinct targets=5")
    print("h1 hold=3/2 cv=5/4; h2 hold=11/4 cv=9/4")
    print("paired hold-cv: h1=1/4 h2=1/2")
    print("boundary, future_event, late_value, unpaired, duplicate rejected; fictional data")

if __name__ == "__main__":
    main()
