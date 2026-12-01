"""Inert synthetic inspection ledger; no actual manufacture, release, acceptance or testing."""
from dataclasses import dataclass
from fractions import Fraction as F

PAPER_SPEC = (F(9), F(11))
Q = F(1, 4)


@dataclass(frozen=True)
class Row:
    item: str
    version: str
    method: str
    value: F | None


def flag(row):
    if not row.version or not row.method or row.value is None:
        return "UNKNOWN"
    if (row.version, row.method) != ("r1", "paper-method"):
        return "OUT_OF_SCOPE"
    lo, hi = row.value-Q, row.value+Q
    a, b = PAPER_SPEC
    if a <= lo and hi <= b:
        return "WITHIN_PAPER"
    if hi < a or lo > b:
        return "OUTSIDE_PAPER"
    return "STRADDLE_PAPER"


def lot(rows):
    if not rows or len({r.item for r in rows}) != len(rows):
        return "INVALID_PAPER_LOT", ()
    values = tuple(flag(r) for r in rows)
    return ("OBSERVED_ALL_IN_PAPER_ONLY" if all(s == "WITHIN_PAPER" for s in values)
            else "NO_COMPLETE_PAPER_SUPPORT", values)


def verify():
    first_article = Row("first", "r1", "paper-method", F(10))
    assert lot([first_article]) == ("OBSERVED_ALL_IN_PAPER_ONLY", ("WITHIN_PAPER",))
    incoming = [Row("edge", "r1", "paper-method", F(43, 4)),
                Row("straddle", "r1", "paper-method", F("10.9")),
                Row("outside", "r1", "paper-method", F("11.5")),
                Row("missing", "r1", "paper-method", None),
                Row("wrong", "r2", "paper-method", F(10))]
    expected = ("WITHIN_PAPER", "STRADDLE_PAPER", "OUTSIDE_PAPER", "UNKNOWN", "OUT_OF_SCOPE")
    assert lot(incoming) == ("NO_COMPLETE_PAPER_SUPPORT", expected)
    # Independent accepted-center, overlap and empty-intersection classification.
    for row, answer in zip(incoming[:3], expected[:3], strict=True):
        center = row.value
        ref = ("WITHIN_PAPER" if F("9.25") <= center <= F("10.75")
               else "OUTSIDE_PAPER" if center < F("8.75") or center > F("11.25")
               else "STRADDLE_PAPER")
        assert ref == answer
    assert lot([incoming[0], incoming[0]]) == ("INVALID_PAPER_LOT", ())
    assert lot([]) == ("INVALID_PAPER_LOT", ())
    assert lot(incoming) != lot([first_article])
    print("PASS: independent center/overlap bounds, synthetic first article does not transfer, refusal and ambiguity")
    print("Inert bookkeeping only; no real products, inspection method, acceptance, disposal or release.")


if __name__ == "__main__":
    verify()
