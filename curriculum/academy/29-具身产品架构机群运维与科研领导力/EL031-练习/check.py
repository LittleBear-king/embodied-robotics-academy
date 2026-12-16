"""Fictional painted paper display; only frozen classroom constants."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Slip:
    ident: str
    item: str
    edition: int
    show: int
    written: int
    field: str
    value: str | None

BASE = (
    Slip("a", "kite", 2, 3, 3, "side", "right"),
    Slip("b", "kite", 2, 3, 4, "side", "right"),
    Slip("c", "kite", 1, 3, 3, "side", "left"),
    Slip("d", "boat", 2, 3, 3, "side", "right"),
    Slip("e", "kite", 2, 4, 4, "side", "left"),
    Slip("f", "kite", 2, 3, 3, "title", None),
)

def view(rows, frame=("kite", 2, 3), cutoff=4, field="side"):
    return tuple(r for r in rows if (r.item, r.edition, r.show) == frame
                 and r.written <= cutoff and r.field == field)

def judgment(rows, expected="left"):
    values = {r.value for r in rows if r.value is not None}
    return ("unknown" if not values else "conflict" if len(values) > 1
            else "as specified" if expected in values else "mismatch")

def check(name, observed, expected):
    if observed != expected:
        raise AssertionError(f"{name}: {observed!r} != {expected!r}")
    print(f"{name}: {observed}")

check("known at 3", tuple(r.ident for r in view(BASE, cutoff=3)), ("a",))
check("retrospective at 4", tuple(r.ident for r in view(BASE)), ("a", "b"))
check("same-value reports do not multiply cases", judgment(view(BASE)), "mismatch")
check("same wording another object separate", tuple(r.ident for r in view(BASE, ("boat",2,3))), ("d",))
check("prior edition not merged", judgment(view(BASE, ("kite",1,3))), "as specified")
check("new show not merged", judgment(view(BASE, ("kite",2,4))), "as specified")
check("missing field value", judgment(view(BASE, field="title")), "unknown")
check("absent report", judgment(view(BASE, cutoff=2)), "unknown")
new = BASE + (replace(BASE[0], ident="g", written=4, value="left"),)
check("same scope contradictory evidence", judgment(view(new)), "conflict")
check("later conflict does not rewrite interim view", judgment(view(new, cutoff=3)), "mismatch")
check("original words remain unchanged", BASE[0].value, "right")
