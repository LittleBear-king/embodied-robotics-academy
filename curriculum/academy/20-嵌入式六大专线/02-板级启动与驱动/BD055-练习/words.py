"""Pure paper symbol grouping; no encoded external frames or interfaces."""
from dataclasses import dataclass


def _contract(width, order):
    if type(width) is not int or width <= 0 or order not in ("high", "low"):
        raise ValueError("invalid paper word contract")


def decode(bits, width, order):
    _contract(width, order)
    if (not bits or len(bits) % width
            or any(type(bit) is not int or bit not in (0, 1) for bit in bits)):
        raise ValueError("expected nonempty exact groups of symbols")
    weights = range(width-1, -1, -1) if order == "high" else range(width)
    return tuple(sum(bits[base + i] * 2**weight for i, weight in enumerate(weights))
                 for base in range(0, len(bits), width))


def join_words(groups, width, order):
    _contract(width, order)
    if not groups or any(type(x) is not int or not 0 <= x < 2**width for x in groups):
        raise ValueError("invalid paper group value")
    weights = range(len(groups)-1, -1, -1) if order == "high" else range(len(groups))
    return sum(group * (2**width)**weight for group, weight in zip(groups, weights))


@dataclass(frozen=True)
class View:
    state: str
    values: tuple[int, ...] = ()


def inspect(bits, width, order, known_width, bound_order):
    if known_width is not True or bound_order is not True:
        return View("unproved")
    try:
        return View("decoded", decode(bits, width, order))
    except ValueError:
        return View("malformed")
