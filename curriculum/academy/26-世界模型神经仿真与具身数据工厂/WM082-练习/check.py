"""Exact integer paper motifs, no external input."""
from fractions import Fraction as F
from itertools import product

MOTIF = (0, 1, 3, 1, 0, -1, -3, -1)
PERIOD = len(MOTIF)
CAND = range(5)
T = range(32)


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def x(t):
    return MOTIF[t % PERIOD]


def pairs(y, support, lag):
    if not support:
        raise ValueError("no common observed pairs")
    return [(y[t], x(t-lag)) for t in support]


def direct(y, support, lag):
    points = pairs(y, support, lag)
    return F(sum((a-b)**2 for a, b in points), len(points))


def by_slot(y, support, lag):
    if not support:
        raise ValueError("no common observed pairs")
    n, sum_y, sum_yy = [0]*PERIOD, [0]*PERIOD, [0]*PERIOD
    for t in support:
        r = t % PERIOD
        n[r] += 1
        sum_y[r] += y[t]
        sum_yy[r] += y[t]**2
    ref = [x(r-lag) for r in range(PERIOD)]
    return F(sum(sum_yy) + sum(a*b*b for a, b in zip(n, ref))
             - 2*sum(a*b for a, b in zip(sum_y, ref)), sum(n))


def profile(y, support, candidates):
    return {d: direct(y, support, d) for d in candidates}


def best(loss):
    value = min(loss.values())
    return tuple(d for d, score in loss.items() if score == value), value


def correlation_sign_and_square(points):
    n = len(points)
    a, b = map(sum, zip(*points))
    cross = n*sum(x*y for x, y in points)-a*b
    u = n*sum(x*x for x, _ in points)-a*a
    v = n*sum(y*y for _, y in points)-b*b
    if not u*v:
        return None
    return (cross > 0)-(cross < 0), F(cross*cross, u*v)


def finite_support(y, reference, lags):
    return tuple(t for t in y if all(t-d in reference for d in lags))


fixed = {t: x(t-1) for t in T}
drift = {t: x(t-(1+t//8)) for t in T}
scaled = {t: 2*x(t)+1 for t in T}
windows = tuple(tuple(range(start, start+8)) for start in range(0, len(T), 8))
checks = 0
for data, win in product((fixed, drift), windows):
    for flags in product((False, True), repeat=8):
        mask = tuple(t for t, accept in zip(win, flags) if accept)
        if not mask:
            continue
        for lag in CAND:
            equal(direct(data, mask, lag), by_slot(data, mask, lag), "independent masked moments")
            checks += 1

equal(tuple(sum(x(t)*x(t-k) for t in range(8)) for k in range(8)),
      (22, 12, 0, -12, -22, -12, 0, 12), "circular cross products")
equal(tuple(best(profile(fixed, w, CAND))[0] for w in windows), ((1,),)*4, "fixed phase")
equal(tuple(best(profile(drift, w, CAND))[0] for w in windows), ((1,), (2,), (3,), (4,)), "stepped phase")
equal(tuple(direct(drift, w, 0) for w in windows), (F(5, 2), F(11, 2), F(17, 2), F(11)), "on-index means")
equal(direct(drift, tuple(T), 0), F(55, 8), "on-index overall")
equal(best(profile(drift, tuple(T), CAND)), ((2, 3), F(21, 8)), "global compromise")
equal(best(profile(fixed, windows[0], (1, 9))), ((1, 9), F(0)), "whole-period alias")
equal(best(profile(fixed, (0, 4), CAND)), ((1, 3), F(0)), "masked local ambiguity")
equal(best(profile(fixed, (0, 1, 4), CAND)), ((1,), F(0)), "one distinguishing sample")
equal(direct(scaled, windows[0], 0), F(15, 4), "scale/offset error")
equal(correlation_sign_and_square(pairs(scaled, windows[0], 0)), (1, F(1)), "scale/offset similarity")
equal(correlation_sign_and_square([(2, 2)]*4), None, "constant variance")
equal(correlation_sign_and_square(pairs(fixed, windows[0], 5)), (-1, F(1)), "antiphase sign")
equal(finite_support(range(4), set(range(4)), (0, 2)), (2, 3), "finite support, no wrap")
try:
    direct(fixed, (), 0)
except ValueError as error:
    equal(str(error), "no common observed pairs", "empty support")
else:
    raise ValueError("empty support accepted")
known = (0, 4)
seen_error = sum((fixed[t]-x(t))**2 for t in known)
free = [t for t in range(8) if t not in known]
bounds = (F(seen_error, 8), F(seen_error + sum(max((z-x(t))**2 for z in range(-3, 4))
                                              for t in free), 8))
equal(bounds, (F(1, 4), F(69, 4)), "finite-clock missing-value bounds")
print(f"masked direct versus phase-bin comparisons: {checks}")
print("fixed local shift 1; stepped local shifts 1,2,3,4; global compromise 2,3")
print("aliased cycles, finite support, phase ties, signed correlation and missingness bounds checked")
