"""Inert interval adjudication exercise, no physical measurements or release."""
from dataclasses import dataclass, replace
from fractions import Fraction as F

UNITS = {"mm": F(1), "um": F(1, 1000), "m": F(1000)}
SPEC = F("9.95"), F("10.05")


@dataclass(frozen=True)
class Report:
    name: str
    value: str | None
    unit: str
    increment: str | None
    other_bound: str | None
    rounding_separate: bool | None
    context: str | None


def interval(record):
    names = ("value", "increment", "other_bound", "rounding_separate", "context")
    if (any(getattr(record, k) is None for k in names)
            or record.unit not in UNITS or record.context != "toy-A"
            or type(record.rounding_separate) is not bool
            or any(type(getattr(record, k)) is not str
                   for k in ("value", "increment", "other_bound"))):
        return None
    try:
        value, inc, bound = map(F, (record.value, record.increment, record.other_bound))
    except (ValueError, ZeroDivisionError):
        return None
    if inc <= 0 or bound < 0:  # policy input not credible
        return None
    if (value / inc).denominator != 1:  # toy grid starts at declared coordinate 0
        return None
    factor = UNITS[record.unit]
    half = (bound + inc/2 if record.rounding_separate else bound) * factor
    return factor*value - half, factor*value + half


def classify(record, spec=SPEC):
    lo, hi = spec
    if lo > hi:
        raise ValueError("unusable paper specification")
    support = interval(record)
    if support is None:
        return "UNKNOWN", None
    a, b = support
    if lo <= a and b <= hi:
        return "ACCEPT", support
    if b < lo or a > hi:
        return "REJECT", support
    return "REMEASURE", support


GOOD = Report("central", "10.00", "mm", "0.02", "0.01", True, "toy-A")
FIXTURES = (
    GOOD,
    replace(GOOD, name="equivalent um", value="10000", unit="um", increment="20", other_bound="10"),
    replace(GOOD, name="clear high", value="10.08"),
    replace(GOOD, name="cross high", value="10.04"),
    replace(GOOD, name="unknown bound", other_bound=None),
    replace(GOOD, name="touch within", value="10.03", increment="0.01", other_bound="0.015"),
    replace(GOOD, name="touch outside", value="10.07", increment="0.01", other_bound="0.015"),
    replace(GOOD, name="budget already total", value="10.04", other_bound="0.01", rounding_separate=False),
    replace(GOOD, name="wrong context", context="toy-B"),
)


def verify():
    out = [classify(row) for row in FIXTURES]
    assert [decision for decision,_ in out] == [
        "ACCEPT", "ACCEPT", "REJECT", "REMEASURE", "UNKNOWN",
        "ACCEPT", "REMEASURE", "ACCEPT", "UNKNOWN"]
    assert out[0][1] == out[1][1] == (F("9.98"), F("10.02"))
    assert out[3][1] == (F("10.02"), F("10.06"))
    assert out[5][1][1] == out[6][1][0] == SPEC[1]
    assert out[7][1] == (F("10.03"), F("10.05"))
    assert classify(replace(GOOD, value="9.90"))[0] == "REJECT"
    assert classify(replace(GOOD, value="9.96"))[0] == "REMEASURE"
    assert classify(replace(GOOD, value="10.03"))[0] == "UNKNOWN"
    for record in (replace(GOOD, unit="unknown"), replace(GOOD, other_bound="-1"),
                   replace(GOOD, increment="0"), replace(GOOD, rounding_separate=None),
                   replace(GOOD, increment="NaN"), replace(GOOD, value="1/0")):
        assert classify(record) == ("UNKNOWN", None)
    try:
        classify(GOOD, (F(2), F(1)))
    except ValueError:
        pass
    else:
        raise AssertionError("malformed specification accepted")
    return out


if __name__ == "__main__":
    out = verify()
    print("PASS: unit invariance, inclusive bounds, overlap and incomplete evidence")
    for record, result in zip(FIXTURES, out):
        label, endpoints = result
        print(record.name, label, None if endpoints is None else [float(x) for x in endpoints])
    print("PAPER DECISIONS ONLY: no actual inspection, risk level or release.")
