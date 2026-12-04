"""Paper digits and supplied evidence only. No I/O."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Card:
    identity: bool | None
    delivered: bool | None
    parts: tuple[int, ...]
    keys: tuple[str | None, ...]
    fresh: bool | None


@dataclass(frozen=True)
class Outcome:
    state: str
    exact: Fraction | None = None
    rounded: int | None = None


def convert(high, low):
    if any(type(n) is not int or not 0 <= n < 16 for n in (high, low)):
        raise ValueError("expected paper digits in 0..15")
    unsigned = 16 * high + low
    signed = unsigned - 256 if unsigned >= 128 else unsigned
    return Fraction(125 * signed, 2)


def exact_sample(high, low):
    exact = convert(high, low)
    nearest = int(abs(exact) + Fraction(1, 2))
    return Outcome("sample", exact, -nearest if exact < 0 else nearest)


def assess(card):
    if card.identity is not True:
        return Outcome("identity-unproved")
    if (card.delivered is not True or len(card.parts) != 2
            or any(type(n) is not int or not 0 <= n < 16 for n in card.parts)):
        return Outcome("incomplete")
    if (len(card.keys) != 2 or not all(card.keys) or card.keys[0] != card.keys[1]):
        return Outcome("snapshot-unproved")
    if card.fresh is not True:
        return Outcome("age-unproved")
    return exact_sample(*card.parts)
