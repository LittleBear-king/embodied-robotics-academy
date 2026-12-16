from fractions import Fraction as F
from itertools import combinations_with_replacement

Y = (0, 1, 2, 5)
PAPER = {"A": (0, 2), "B": (-1, 5), "C": (0, 3), "D": (-1, 3)}

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def validate(l, u, alpha):
    need(0 < alpha < 1, "alpha")
    need(l <= u, "crossed")

def parts(l, u, y, alpha):
    validate(l, u, alpha)
    return u-l, 2 * max(0, l-y) / alpha, 2 * max(0, y-u) / alpha

def pinball(tau, residual):
    return max(tau*residual, (tau-1)*residual)

def via_quantiles(l, u, y, alpha):
    validate(l, u, alpha)
    tau = alpha/2
    return 2*(pinball(tau, y-l)+pinball(1-tau, y-u))/alpha

def evaluate(y, interval, alpha):
    need(bool(y), "empty")
    l, u = interval
    subtotal = [F(0)]*3
    for z in y:
        p = parts(l, u, z, alpha)
        need(sum(p) == via_quantiles(l, u, z, alpha), "quantile path")
        subtotal = [a+b for a, b in zip(subtotal, p)]
    return F(sum(l <= z <= u for z in y), len(y)), tuple(a/len(y) for a in subtotal)

def wis(median, intervals, y):
    alphas = tuple(a for a, _, _ in intervals)
    need(len(alphas) == len(set(alphas)), "duplicate level")
    value = F(abs(y-median), 2)
    for alpha, l, u in intervals:
        value += alpha/2 * sum(parts(l, u, y, alpha))
    return value/(len(intervals)+F(1, 2))

def reject(fn, expected):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == expected, "wrong rejection")
    else:
        raise ValueError("bad acceptance")

def main():
    alpha = F(1, 4)
    results = {key: evaluate(Y, iv, alpha) for key, iv in PAPER.items()}
    need(results == {
        "A": (F(3, 4), (2, 0, 6)), "B": (1, (6, 0, 0)),
        "C": (F(3, 4), (3, 0, 4)), "D": (F(3, 4), (4, 0, 4)),
    }, "paper")
    for key, (hits, p) in results.items():
        print(key, "coverage", hits, "width/lower/upper", "/".join(map(str, p)), "score", sum(p))
    tie = F(3, 8)
    need(sum(evaluate(Y, PAPER["A"], tie)[1]) == sum(evaluate(Y, PAPER["B"], tie)[1]) == 6, "tie")
    need(sum(evaluate(Y, PAPER["A"], F(1, 2))[1]) == 5, "levels")
    need(wis(2, ((F(1, 2), 1, 3), (F(1, 4), 0, 4)), 5) == F(11, 5), "wis")
    seq = (0, 0, 1, 2, 5, 9, 9, 10)
    grid = {pair: sum(evaluate(seq, pair, F(1, 2))[1])
            for pair in combinations_with_replacement(range(-1, 12), 2)}
    need({p for p, s in grid.items() if s == min(grid.values())} == {(0, 9), (1, 9)}, "grid minimizers")
    need(parts(0, 2, 0, alpha) == parts(0, 2, 2, alpha) == (2, 0, 0), "ends")
    reject(lambda: parts(2, 1, 0, alpha), "crossed")
    reject(lambda: parts(0, 2, 1, F(0)), "alpha")
    reject(lambda: evaluate((), (0, 2), alpha), "empty")
    reject(lambda: wis(0, ((alpha, 0, 2), (alpha, 0, 3)), 1), "duplicate level")
    print("A/B tie at alpha=3/8; grid minimizers [0,9] [1,9]; WIS 11/5")
    print("four invalid inputs rejected; authored integer examples only")

if __name__ == "__main__":
    main()
