"""Fictional five-volume capstone check; never a design or production approval."""
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).with_name("G100_证据五卷")
ROLES = ("01-解析卷.md", "02-数值卷.md", "03-热卷.md", "04-制造卷.md", "05-资格卷.md")


def analytic(x):
    return x*x+4, F(x*x, 2)+5


def ranges(row):
    if row is None:
        return "UNKNOWN"
    lo, hi = row
    return "IN_PAPER" if 0 <= lo <= hi <= 2 else "NOT_COMPLETELY_IN_PAPER"


def verify():
    assert {p.name for p in ROOT.glob("*.md")} == set(ROLES)
    assert all((ROOT / role).read_text(encoding="utf-8").strip() for role in ROLES)
    # Independent signed polynomial proof across all recorded paper points.
    for x in (1, 2):
        a, b = analytic(x)
        assert b-a == 1-F(x*x, 2)
    assert analytic(1) == (5, F(11, 2))
    a, b = analytic(2)
    assert (a, b) == (8, 7)
    for true, coarse, fine in ((a, F(17, 2), F(33, 4)), (b, F(15, 2), F(29, 4))):
        assert (coarse-true, fine-true) == (F(1, 2), F(1, 4))
    assert (F(a, 4), b/4) == (2, F(7, 4))
    assert [ranges(row) for row in ((F(1, 2), F(3, 2)), (F(3, 2), F(5, 2)), None)] == [
        "IN_PAPER", "NOT_COMPLETELY_IN_PAPER", "UNKNOWN"]
    qualification = (ROOT / ROLES[-1]).read_text(encoding="utf-8")
    assert "未审" in qualification and "禁止" in qualification
    print("PASS: five fictional volumes and independent detailed paper checks")
    print("No actual motor, safety, operation, manufacture, qualification or approval.")


if __name__ == "__main__":
    verify()
