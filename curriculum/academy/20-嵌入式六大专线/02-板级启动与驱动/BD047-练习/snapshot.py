"""Two decimal digit cards, one imaginary publication, no interfaces."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Part:
    stream: str
    era: str
    generation: int | None
    role: str
    digit: int

    def __post_init__(self):
        if self.role not in ("H", "L") or type(self.digit) is not int or not 0 <= self.digit < 10:
            raise ValueError("expected a labeled paper digit")


def audit(parts):
    rows = {p.role: p for p in parts}
    if len(parts) != 2 or set(rows) != {"H", "L"}:
        return "unresolved", None
    high, low = rows["H"], rows["L"]
    if not high.stream or not high.era or (high.stream, high.era) != (low.stream, low.era):
        return "unresolved", None
    if any(type(p.generation) is not int or p.generation < 0 for p in (high, low)):
        return "unresolved", None
    if high.generation != low.generation:
        return "torn", None
    return "coherent", 10 * high.digit + low.digit


def replay(order, locked):
    if sorted(order) != ["H", "L", "U"]:
        raise ValueError("expected one of each mark")
    current = 0
    opened = None
    fragments = {}
    for mark in order:
        if mark == "U":
            current = 1
        else:
            if opened is None:
                opened = current
            source = opened if locked else current
            hi, lo = divmod((19, 20)[source], 10)
            fragments[mark] = Part("A", "Q", source, mark, hi if mark == "H" else lo)
    return fragments["H"], fragments["L"]
