"""Abstract half-life rules only, not an ADC configuration."""
from fractions import Fraction


def _exact(value):
    if type(value) not in (int, Fraction):
        raise ValueError("expected exact paper number")
    return Fraction(value)


def error_after(initial, count):
    initial = _exact(initial)
    if initial < 0 or type(count) is not int or count < 0:
        raise ValueError("expected a nonnegative error and integral count")
    return initial / (1 << count)


def halves(initial, cap):
    initial, cap = _exact(initial), _exact(cap)
    if initial < 0 or cap <= 0:
        raise ValueError("expected a nonnegative error and positive cap")
    count = 0
    while initial > cap:
        initial /= 2
        count += 1
    return count


def decide(initial, cap, half_window, budget):
    target = halves(initial, cap)
    budget = _exact(budget)
    if budget < 0:
        raise ValueError("expected a nonnegative budget")
    if half_window is None:
        return "unproved"
    lo, hi = map(_exact, half_window)
    if not 0 < lo <= hi:
        raise ValueError("expected positive ordered half intervals")
    if target * hi <= budget:
        return "covered"
    if target * lo > budget:
        return "outside"
    return "undetermined"
