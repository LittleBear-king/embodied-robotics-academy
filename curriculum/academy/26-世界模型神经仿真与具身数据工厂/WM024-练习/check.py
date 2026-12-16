"""Exact classroom arithmetic. All notes and latent truths are invented."""
from fractions import Fraction as F
from itertools import product


def need(p, why):
    if not p:
        raise ValueError(why)


def outcomes(mode, n):
    if mode == "bias":
        yield (1,) * n, F(1)
    elif mode == "shared":
        for k in (-1, 1):
            yield (k,) * n, F(1, 2)
    elif mode == "independent":
        for xs in product((-1, 1), repeat=n):
            yield xs, F(1, 2**n)
    else:
        raise ValueError("unknown noise")


def enumerate_moments(mode, n):
    m1 = m2 = r2 = 0
    for xs, w in outcomes(mode, n):
        avg = F(sum(xs), n)
        m1 += avg * w
        m2 += avg**2 * w
        r2 += F(sum(x*x for x in xs), n) * w
    return m1, m2 - m1*m1, r2


def analytic(mode, n):
    # E[e], Var[e], Cov[e_i, e_j] for distinct records, E[e^2].
    mean, var, cov, mse = {"bias": (1, 0, 0, 1),
                            "independent": (0, 1, 0, 1),
                            "shared": (0, 1, 1, 1)}[mode]
    return F(mean), F(n*var + n*(n-1)*cov, n*n), F(mse)


def quantize(x, step):
    need(step > 0, "positive bin width required")
    return (x // step) * step


def observe(truth, error, cutoff):
    z = truth + error
    return z if z < cutoff else None


def censor_test():
    rows = [(x, e, observe(x, e, 2)) for x in (0, 1, 2) for e in (-1, 1)]
    kept = [(x, e, z) for x, e, z in rows if z is not None]
    paired_mean = F(sum(e for x, e, z in rows), len(rows))
    selected_mean = F(sum(z - x for x, e, z in kept), len(kept))
    zero_error = F(sum((0 if z is None else z) - x for x, e, z in rows), len(rows))
    need((len(kept), paired_mean, selected_mean, zero_error) == (4, 0, F(-1, 2), F(-5, 6)),
         "missingness selection and substitution")
    return selected_mean, zero_error


def main():
    comps = 0
    for n in range(1, 11):
        for mode in ("bias", "independent", "shared"):
            need(enumerate_moments(mode, n) == analytic(mode, n), "moment drift")
            comps += 1
    need(len({analytic(m, 4)[2] for m in ("bias", "independent", "shared")}) == 1,
         "equal pointwise RMS")
    need(analytic("independent", 4) != analytic("shared", 4), "dependence hidden by marginals")
    grid = (F(-1, 4), F(0), F(3, 2), F(2), F(9, 4))
    vals = [quantize(x, 2) for x in grid]
    need(vals == [-2, 0, 0, 2, 2], "half-open bins and negative floor")
    selected, zeros = censor_test()
    print("moment comparisons:", comps)
    print("pointwise unit MSE; errors of group mean [E, Var]:",
          *(analytic(m, 4)[:2] for m in ("bias", "independent", "shared")))
    print("quantized grid:", vals)
    print("conditional kept mean / zero-filled mean:", selected, zeros)


if __name__ == "__main__":
    main()
