"""Fixed classroom clock graph and closed-form counter. No I/O."""
from fractions import Fraction


def rates(parent, divider, policy, prescale, top):
    if type(parent) not in (int, Fraction) or parent <= 0:
        raise ValueError("positive exact classroom frequency required")
    if type(divider) is not int or divider not in (1, 2, 4) or policy not in ("direct", "conditional"):
        raise ValueError("unknown classroom graph")
    if type(prescale) is not int or prescale < 1 or type(top) is not int or top < 0:
        raise ValueError("invalid classroom counter")
    bus = Fraction(parent)/divider
    kernel = 2*bus if policy == "conditional" and divider > 1 else bus
    count = kernel/prescale
    return bus, kernel, count, count/(top+1)


def updates(top, start, edge_count):
    if not all(type(x) is int for x in (top, start, edge_count)) or not 0 <= start <= top or edge_count < 0:
        raise ValueError("invalid starting state or edge count")
    return tuple(range(top-start+1, edge_count+1, top+1))
