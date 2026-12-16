"""Static fictional paper flipbook, no actual runtime inspection."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Witness:
    book: str
    turn: int
    begin: int
    end: int
    field: str
    value: str

ROWS = (
    Witness("bird", 2, 2, 4, "shape", "circle"),
    Witness("bird", 2, 4, 5, "count", "one"),
    Witness("bird", 1, 2, 3, "count", "one"),
    Witness("boat", 2, 2, 3, "count", "one"),
)

def values(rows, field, slot, book="bird", turn=2):
    return sorted({r.value for r in rows if (r.book, r.turn, r.field) == (book, turn, field)
                   and r.begin <= slot < r.end})

def report(rows, slot):
    result = [values(rows, f, slot) for f in ("shape", "count")]
    if any(len(v) > 1 for v in result):
        return "conflict"
    if any(len(v) == 0 for v in result):
        return "incomplete"
    return tuple(v[0] for v in result)

def check(name, got, expected):
    if got != expected:
        raise AssertionError(f"{name}: {got!r} != {expected!r}")
    print(f"{name}: {got}")

check("shape seen exactly at first slot", values(ROWS, "shape", 2), ["circle"])
check("shape right boundary not included", values(ROWS, "shape", 4), [])
check("second field seen later", values(ROWS, "count", 4), ["one"])
check("disjoint witnesses cannot establish joint view", [report(ROWS, s) for s in (2, 3, 4)], ["incomplete"] * 3)
check("prior turn actually holds count", values(ROWS, "count", 2, turn=1), ["one"])
check("other object actually holds count", values(ROWS, "count", 2, book="boat"), ["one"])
check("neither acts as current joint witness", report(ROWS, 2), "incomplete")
aligned = ROWS + (replace(ROWS[1], begin=3, end=4),)
check("aligned observation supplies joint state", report(aligned, 3), ("circle", "one"))
check("aligned observation does not prove earlier slot", report(aligned, 2), "incomplete")
conflicting = aligned + (replace(ROWS[0], value="square"),)
check("conflict does not pick latest row", report(conflicting, 3), "conflict")
check("model source preserved", tuple(r.begin for r in ROWS), (2, 4, 2, 2))
