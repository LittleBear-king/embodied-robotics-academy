"""Paper-only probabilities. No inspection, lot disposition, or external I/O."""
from fractions import Fraction as F
from math import comb


def is_probability(p):
    return type(p) is F and 0 <= p <= 1


def accept_probability(N, D, n, c, sensitivity=F(1)):
    """Uniform no-replacement sample, independent detection, no false positives."""
    if (any(type(x) is not int for x in (N, D, n, c)) or
            N <= 0 or not 0 <= D <= N or not 0 <= n <= N or not 0 <= c <= n or
            not is_probability(sensitivity)):
        raise ValueError("invalid synthetic finite-lot parameters")
    answer = F(0)
    for true_hits in range(max(0, n - (N - D)), min(D, n) + 1):
        choose = F(comb(D, true_hits)*comb(N-D, n-true_hits), comb(N, n))
        detects_at_most_c = sum(
            comb(true_hits, k) * sensitivity**k * (1-sensitivity)**(true_hits-k)
            for k in range(min(c, true_hits) + 1)
        )
        answer += choose * detects_at_most_c
    return answer


def binomial_zero(n, p):
    """Independent trials under a fixed event probability, not a finite-lot sample."""
    if type(n) is not int or n < 0 or not is_probability(p):
        raise ValueError("invalid trial count or event probability")
    return (1 - p)**n
