"""Exact rational calculations for fixed fictional drawings."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from math import comb, factorial, prod

HALF = F(1, 2)
SIZES = (1, 2, 3, 4)
OBSERVED = ((1, 1), (2, 2), (3, 0), (4, 0))


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def analytic_pmf(size, alpha):
    return tuple((1-alpha)*F(comb(size, k), 2**size)
                 + (alpha/2 if k in (0, size) else 0) for k in range(size + 1))


def enumerated_pmf(size, alpha):
    pmf = [F(0) for _ in range(size + 1)]
    for bits in product((0, 1), repeat=size):
        pmf[sum(bits)] += (1-alpha)*F(1, 2**size)
    for shared in (0, 1):
        pmf[shared*size] += alpha/2
    return tuple(pmf)


def convolution(pmfs):
    total = {0: F(1)}
    for pmf in pmfs:
        result = defaultdict(F)
        for old_count, old_mass in total.items():
            for count, mass in enumerate(pmf):
                result[old_count + count] += old_mass*mass
        total = result
    return total


def moments(dist):
    equal(sum(dist.values()), F(1), "probability mass")
    mean = sum(value*mass for value, mass in dist.items())
    return mean, sum((value-mean)**2*mass for value, mass in dist.items())


def design_effect(sizes, rho):
    return 1 + rho*(F(sum(m*m for m in sizes), sum(sizes))-1)


def closed_row_variance(sizes, rho):
    return design_effect(sizes, rho)*F(1, 4*sum(sizes))


def closed_draw_variance(sizes, rho):
    return F(1, 4*len(sizes)**2)*sum(rho+(1-rho)/m for m in sizes)


def joint_draw_distribution(sizes, pmfs):
    numbers = defaultdict(F)
    for terms in product(*(tuple(enumerate(pmf)) for pmf in pmfs)):
        mean = sum(F(k, m) for m, (k, _) in zip(sizes, terms))/len(sizes)
        numbers[mean] += prod(mass for _, mass in terms)
    return numbers


alpha_grid = (F(0), F(1, 3), HALF, F(1))
comparisons = 0
for m, alpha in product(range(1, 7), alpha_grid):
    equal(analytic_pmf(m, alpha), enumerated_pmf(m, alpha), "per-drawing PMF")
    comparisons += 1

configs = ((4, 4), SIZES, (2, 2, 3, 3), (1, 1, 1), (3, 3, 3))
for sizes, rho in product(configs, alpha_grid):
    pmfs = tuple(analytic_pmf(m, rho) for m in sizes)
    row_dist = {F(k, sum(sizes)): prob for k, prob in convolution(pmfs).items()}
    equal(moments(row_dist), (HALF, closed_row_variance(sizes, rho)), "row exact versus covariance")
    independent = tuple(enumerated_pmf(m, rho) for m in sizes)
    equal(moments(joint_draw_distribution(sizes, independent)),
          (HALF, closed_draw_variance(sizes, rho)), "draw exact versus covariance")

equal(design_effect(SIZES, HALF), F(2), "unequal size effect")
equal(design_effect((2, 2, 3, 3), HALF), F(9, 5), "different effective size at same N and G")
equal(closed_row_variance(SIZES, HALF), F(1, 20), "row model variance")
equal(closed_draw_variance(SIZES, HALF), F(73, 1536), "draw model variance")
shared = analytic_pmf(4, F(1))
equal(shared, (HALF, 0, 0, 0, HALF), "shared-only discrete negative control")
equal(analytic_pmf(4, F(0))[2] > 0, True, "incorrect independent model allows two reds")


def estimators(draws):
    if not draws or any(m <= 0 or not 0 <= s <= m for m, s in draws):
        raise ValueError("nonempty valid drawings required")
    return F(sum(s for _, s in draws), sum(m for m, _ in draws)), sum(F(s, m) for m, s in draws)/len(draws)


def observed_variances(draws):
    if len(draws) < 2:
        raise ValueError("at least two draws required for variance")
    row, draw = estimators(draws)
    g, n = len(draws), sum(m for m, _ in draws)
    return (F(g, g-1)*sum((s-row*m)**2 for m, s in draws)/n**2,
            sum((F(s, m)-draw)**2 for m, s in draws)/(g*(g-1)))


equal(estimators(OBSERVED), (F(3, 10), HALF), "different estimands")
equal(observed_variances(OBSERVED), (F(47, 750), F(1, 12)), "observed clusters")
copies = tuple((m*2, s*2) for m, s in OBSERVED)
equal(estimators(copies), estimators(OBSERVED), "row duplicates leave points unchanged")
equal(observed_variances(copies), observed_variances(OBSERVED), "copies are not independent new groups")
for invalid, call in (((), estimators), (((0, 0),), estimators), (((1, 1),), observed_variances)):
    try:
        call(invalid)
    except ValueError:
        pass
    else:
        raise ValueError("invalid sample accepted")


def ordered_bootstrap(draws):
    g = len(draws)
    row, draw = defaultdict(F), defaultdict(F)
    for sequence in product(draws, repeat=g):
        r, d = estimators(sequence)
        row[r] += F(1, g**g)
        draw[d] += F(1, g**g)
    return row, draw


def composition_bootstrap(draws):
    g = len(draws)
    row, draw = defaultdict(F), defaultdict(F)
    for counts in product(range(g+1), repeat=g):
        if sum(counts) != g:
            continue
        multiplicity = factorial(g)//prod(factorial(k) for k in counts)
        weight = F(multiplicity, g**g)
        total_red = sum(k*s for k, (_, s) in zip(counts, draws))
        total_circles = sum(k*m for k, (m, _) in zip(counts, draws))
        row[F(total_red, total_circles)] += weight
        draw[sum(k*F(s, m) for k, (m, s) in zip(counts, draws))/g] += weight
    return row, draw


row, draw = ordered_bootstrap(OBSERVED)
equal((row, draw), composition_bootstrap(OBSERVED), "ordered versus composition bootstrap")
equal(moments(draw), (HALF, F(1, 16)), "empirical draw mean and variance")
equal(estimators((OBSERVED[1],)*4)[0], F(1), "bootstrap recomputes its denominator")
equal(F(4*OBSERVED[1][1], 10) != F(1), True, "fixed denominator is wrong")
print(f"{comparisons} exact drawing PMFs; {len(configs)*len(alpha_grid)} joint model configurations")
print("observed estimates:", *estimators(OBSERVED), "; clustered variances:", *observed_variances(OBSERVED))
print(f"ordered vs weighted cluster bootstrap: {len(OBSERVED)**len(OBSERVED)} resamples; draw variance {moments(draw)[1]}")
print("zero and full dependence, unequal sizes, repeated copies, denominator and invalid sample controls passed")
