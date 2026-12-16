"""Pure paper budget intervals, no clock/model/hardware/network."""
from dataclasses import dataclass
from fractions import Fraction

TO_TICKS = {"tick": Fraction(1), "half-tick": Fraction(1, 2)}
PLAN = {"prepare", "handoff", "review"}


@dataclass(frozen=True)
class Line:
    key: str
    low: int
    high: int
    unit: str
    scenario: str


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def budget(lines, scenario, ceiling):
    eligible = {}
    excluded = 0
    for row in lines:
        if row.scenario != scenario:
            excluded += 1
            continue
        need(row.key in PLAN and row.unit in TO_TICKS, "unknown item or unit")
        need(row.key not in eligible, "duplicate item")
        need(0 <= row.low <= row.high, "invalid bounds")
        mul = TO_TICKS[row.unit]
        eligible[row.key] = (row.low * mul, row.high * mul)
    missing = tuple(sorted(PLAN - eligible.keys()))
    low = sum(a for a, _ in eligible.values())
    high = sum(b for _, b in eligible.values())
    if missing:
        return "incomplete", low, None, missing, excluded
    status = ("bounded-within" if high <= ceiling else
              "bounded-over" if low > ceiling else "straddles")
    return status, low, high, (), excluded


def main():
    rows = [
        Line("prepare", 4, 8, "half-tick", "A"),
        Line("handoff", 1, 3, "tick", "A"),
        Line("review", 2, 4, "tick", "A"),
        Line("review", 1, 1, "tick", "other"),
    ]
    need(budget(rows, "A", 11) == ("bounded-within", 5, 11, (), 1), "touch ceiling")
    need(budget(rows, "A", 10) == ("straddles", 5, 11, (), 1), "straddles")
    need(budget(rows, "A", 4) == ("bounded-over", 5, 11, (), 1), "over ceiling")
    need(budget(rows[:2] + rows[3:], "A", 11) == ("incomplete", 3, None, ("review",), 1),
         "foreign row does not close missing item")
    need(budget(rows[::-1], "A", 11) == budget(rows, "A", 11), "reordered lines")
    for patch, result in [
        (rows + [rows[0]], "duplicate item"),
        (rows + [Line("prepare", 1, 2, "unknown", "A")], "unknown item or unit"),
        ([Line("prepare", 8, 4, "half-tick", "A")] + rows[1:], "invalid bounds"),
    ]:
        try:
            budget(patch, "A", 11)
        except ValueError as err:
            need(str(err) == result, "wrong rejection")
        else:
            raise RuntimeError("invalid receipt passed")
    print("scenario A: normalized bounds 5..11 ticks")
    print("ceiling 11 within, 10 straddles, 4 over; foreign row ignored")
    print("missing review: partial lower 3 and unknown upper; order invariant")
    print("duplicate, unknown unit and reversed bounds rejected; no benchmark or clock")


if __name__ == "__main__":
    main()
