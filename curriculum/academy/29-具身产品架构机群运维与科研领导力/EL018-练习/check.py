"""Pure arithmetic on an invented sequence of coloured paper counters."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Slip:
    reader: str
    booklet: str
    purpose: str
    desk: str
    begin: int
    end: int
    indexes: frozenset

# A copy of a classroom game, distinct from any original objects.
SHEET = (("blue", 2), ("yellow", 1), ("blue", -1), ("yellow", 2))
SLIP = Slip("reader A", "edition 2", "class sum", "desk 1", 3, 6,
            frozenset({0, 1, 2}))
REQUEST = SLIP.indexes

def review(reader, booklet, purpose, desk, visit, wanted, act):
    if (reader, booklet, purpose, desk) != (SLIP.reader, SLIP.booklet, SLIP.purpose, SLIP.desk):
        return "different scope"
    if not SLIP.begin <= visit < SLIP.end:
        return "outside visit"
    if act != "view" or not wanted or not wanted <= SLIP.indexes:
        return "different request"
    return "in scope"

def lesson_result(prefix, shelf=SHEET):
    if sorted(prefix) != list(range(len(prefix))):
        return "incomplete copy"
    totals = {"blue": 0, "yellow": 0}
    for index in sorted(prefix):
        colour, delta = shelf[index]
        totals[colour] += delta
    return tuple(totals.items())

def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

args = (SLIP.reader, SLIP.booklet, SLIP.purpose, SLIP.desk, 4, REQUEST, "view")
def with_arg(i, v):
    return review(*args[:i], v, *args[i + 1:])

check("full classroom case", review(*args), "in scope")
check("different reader", with_arg(0, "reader B"), "different scope")
check("different handout edition", with_arg(1, "edition 1"), "different scope")
check("different purpose", with_arg(2, "other lesson"), "different scope")
check("different desk", with_arg(3, "desk 2"), "different scope")
check("start included", with_arg(4, 3), "in scope")
check("end excluded", with_arg(4, 6), "outside visit")
check("one extra entry", with_arg(5, REQUEST | {3}), "different request")
check("empty request", with_arg(5, frozenset()), "different request")
check("sharing not viewing", with_arg(6, "share"), "different request")
check("ordered paper totals", lesson_result(REQUEST), (("blue", 1), ("yellow", 1)))
check("permitted slice lacks prefix",
      with_arg(5, frozenset({1, 2})), "in scope")
check("slice cannot prove whole prefix",
      lesson_result(frozenset({1, 2})), "incomplete copy")
check("paper fixture unchanged", SHEET, (("blue", 2), ("yellow", 1), ("blue", -1), ("yellow", 2)))
