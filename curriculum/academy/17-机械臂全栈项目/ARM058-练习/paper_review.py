"""Record-approval toy for a worksheet; pure data, no execution or I/O."""
from dataclasses import dataclass
from fractions import Fraction as F


def rational(x):
    if type(x) not in (int, F):
        raise TypeError("worksheet rationals only")
    return F(x)


@dataclass(frozen=True)
class Note:
    clock: str
    era: int
    stamp: tuple
    receipt: F
    position: tuple


@dataclass(frozen=True)
class Evidence:
    status: str
    age_upper: F | None = None
    envelope: tuple | None = None


def assess(note, *, era=3, now=18, horizon=1, max_age=8,
           pace=1, blue=(9, 9), padding=1):
    if note is None:
        return Evidence("missing")
    if (type(era) is not int or era < 0 or type(note.era) is not int
            or note.era < 0 or note.era != era or note.clock != "grid"):
        return Evidence("clock")
    try:
        n, h, a, v, r = map(rational, (now, horizon, max_age, pace, padding))
        l, u = map(rational, note.stamp)
        b0, b1 = map(rational, blue)
        x0, x1 = map(rational, note.position)
        received = rational(note.receipt)
    except (TypeError, ValueError):
        return Evidence("format")
    if min(h, a, v, r) < 0 or l > u or x0 > x1 or b0 > b1:
        return Evidence("format")
    if not u <= received <= n:
        return Evidence("order")
    age = n-l
    if age > a:
        return Evidence("stale", age)
    expansion = v*(age+h)
    red = (x0-expansion, x1+expansion)
    if red[1]+r < b0 or red[0]-r > b1:
        return Evidence("paper_only", age, red)
    return Evidence("unproven", age, red)
