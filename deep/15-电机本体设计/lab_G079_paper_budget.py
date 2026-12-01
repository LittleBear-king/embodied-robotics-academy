"""Exact, offline synthetic interval budget; this script cannot authorize a real test."""
from fractions import Fraction as F
from itertools import product


def bound(estimate, shared_half, a_half, b_half, alignment_half):
    if any(term is None for term in (estimate, shared_half, a_half, b_half, alignment_half)):
        return None
    if min(shared_half, a_half, b_half, alignment_half) < 0:
        raise ValueError("negative half-width")
    # Channel A uses one shared offset term; B uses twice the SAME term.
    # For A-B the resulting coefficient is -1, not zero and not -3.
    radius = shared_half + a_half + b_half + alignment_half
    return estimate - radius, estimate + radius


def corner_reference(estimate, halves):
    # Combine the shared perturbation in the separate channels and then subtract.
    cases = []
    for c, a, b, d in product(*[(-x, x) for x in halves]):
        cases.append((estimate + c + a + d) - (2 * c + b))
    return min(cases), max(cases)


def paper_status(interval, documented, max_comparison):
    if interval is None or documented is None or max_comparison is None:
        return "UNKNOWN_STOP"
    if not documented:
        return "OUTSIDE_PAPER_SCOPE"
    lo, hi = interval
    if hi <= max_comparison:
        return "WITHIN_SYNTHETIC_COMPARISON"
    if lo > max_comparison:
        return "OUTSIDE_SYNTHETIC_COMPARISON"
    return "STRADDLE_REVIEW"


def verify():
    halves = (F("0.12"), F("0.04"), F("0.03"), F("0.05"))
    assert sum(halves) == F("0.24")
    limit = F(1)
    tests = (
        (F(".75"), True, "WITHIN_SYNTHETIC_COMPARISON"),
        (F(".76"), True, "WITHIN_SYNTHETIC_COMPARISON"),
        (F(".77"), True, "STRADDLE_REVIEW"),
        (F("1.25"), True, "OUTSIDE_SYNTHETIC_COMPARISON"),
        (F(".75"), False, "OUTSIDE_PAPER_SCOPE"),
        (F(".75"), None, "UNKNOWN_STOP"),
    )
    for guess, evidence, expected in tests:
        interval = bound(guess, *halves)
        assert interval == corner_reference(guess, halves)
        outcome = paper_status(interval, evidence, limit)
        assert outcome == expected
        print(guess, interval, outcome)
    assert bound(F(".75"), *halves[:-1], None) is None
    assert paper_status(None, True, limit) == "UNKNOWN_STOP"
    assert paper_status((F(".51"), F(".99")), True, None) == "UNKNOWN_STOP"
    try:
        bound(F(".75"), *halves[:-1], -halves[-1])
    except ValueError:
        pass
    else:
        raise AssertionError("accepted negative half-width")
    print("PASS: exact common-source coefficients, independent corners and fail-closed paper states")
    print("All values synthetic. NO REAL TEST AUTHORIZATION.")


if __name__ == "__main__":
    verify()
