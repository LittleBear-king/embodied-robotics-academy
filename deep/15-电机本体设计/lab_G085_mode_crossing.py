"""Paper life curves with synthetic competing modes, not real lifetime or aging guidance."""
from fractions import Fraction as F

VISIBLE = (F(2), F(3), F(4))


def mode_a(x):
    return F(96) / x**2


def mode_b(x, numerator):
    return F(numerator) / x


def first(x, numerator):
    times = {"A": mode_a(x), "B": mode_b(x, numerator)}
    earliest = min(times.values())
    return earliest, tuple(k for k, v in times.items() if v == earliest)


def scoped_model(index, rows, target_evidence):
    if index <= 0 or target_evidence is None or not rows:
        return "UNKNOWN"
    if any(not row[1] for row in rows):
        return "UNKNOWN_MODE_IN_TRAINING"
    lo, hi = min(x for x, _ in rows), max(x for x, _ in rows)
    if not lo <= index <= hi:
        return "OUTSIDE_EVIDENCE_DOMAIN"
    if any(modes != target_evidence for _, modes in rows):
        return "MODE_MISMATCH_OR_CONFLICT"
    return "LOCAL_PAPER_COMPARISON_ONLY"


def verify():
    expected = ((F(24), ("A",)), (F(32, 3), ("A",)), (F(6), ("A",)))
    assert tuple(first(x, 80) for x in VISIBLE) == tuple(first(x, 144) for x in VISIBLE) == expected
    assert tuple(mode_a(x) * x**2 for x in VISIBLE) == (96, 96, 96)
    assert first(F(1), 80) == (F(80), ("B",))
    assert first(F(1), 144) == (F(96), ("A",))
    # Independently solve curve equality and verify the invariant for both.
    for b, crossing in [(80, F(6, 5)), (144, F(2, 3))]:
        assert crossing * b == 96
        assert first(crossing, b)[1] == ("A", "B")
    rows = tuple((x, ("A",)) for x in VISIBLE)
    assert scoped_model(F(3), rows, ("A",)) == "LOCAL_PAPER_COMPARISON_ONLY"
    assert scoped_model(F(3), rows, ("B",)) == "MODE_MISMATCH_OR_CONFLICT"
    assert scoped_model(F(1), rows, ("A",)) == "OUTSIDE_EVIDENCE_DOMAIN"
    assert scoped_model(F(3), rows, None) == "UNKNOWN"
    assert scoped_model(F(3), rows + ((F(2), ()),), ("A",)) == "UNKNOWN_MODE_IN_TRAINING"
    print("PASS: identical visible cases, incompatible exterior models, exact crossing, unknown and out-of-domain")
    print("Artificial model only; no real conditions, life prediction, tests, approval or operations.")


if __name__ == "__main__":
    verify()
