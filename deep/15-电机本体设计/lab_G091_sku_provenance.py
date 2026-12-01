"""Read-only synthetic label/scope audit. No vendor, supplier, product or real 2804 specifications."""
from dataclasses import dataclass

KEY = ("PAPER-A", "r1", "mass_proxy", "sim_weight_scale", "mock_scope_left")
LEVEL = {"catalogue": 2, "labnote": 1, "shelf": 0}


@dataclass(frozen=True)
class Row:
    name: str
    key: tuple
    source: str
    value: int | None


BASE = (
    Row("p1", KEY, "catalogue", 17),
    Row("p2", KEY, "labnote", 18),
    Row("p3", ("2804", *KEY[1:]), "shelf", 99),
    Row("p4", (KEY[0], "r2", *KEY[2:]), "catalogue", 19),
    Row("p5", (*KEY[:3], "different_scale", KEY[4]), "catalogue", 20),
    Row("p6", (*KEY[:4], "mock_scope_right"), "catalogue", 21),
    Row("p7", (*KEY[:2], "other_proxy", *KEY[3:]), "catalogue", 22),
)
CONFLICT = Row("p8", KEY, "catalogue", 16)


def audit(rows, key):
    if not key or len(key) != 5 or not all(key) or key[0] == "2804":
        return "UNRESOLVED_SCOPE", (), ()
    eligible = [r for r in rows if r.key == key and r.value is not None and r.source in LEVEL]
    if not eligible:
        return "MISSING_COMPARABLE", (), ()
    level = max(LEVEL[r.source] for r in eligible)
    top = sorted((r for r in eligible if LEVEL[r.source] == level), key=lambda r: r.name)
    blocked = tuple(sorted(r.name for r in eligible if r.value not in {t.value for t in top}))
    return ("CONFLICT_AT_TOP" if len({t.value for t in top}) != 1 else "PAPER_ROW_FOUND",
            tuple(t.name for t in top), blocked)


def verify():
    assert audit(BASE, KEY) == ("PAPER_ROW_FOUND", ("p1",), ("p2",))
    assert audit(BASE[::-1], KEY) == audit(BASE, KEY)
    assert audit(BASE + (CONFLICT,), KEY) == ("CONFLICT_AT_TOP", ("p1", "p8"), ("p2",))
    assert audit(BASE, ("2804", *KEY[1:])) == ("UNRESOLVED_SCOPE", (), ())
    assert audit(BASE, (*KEY[:4], None)) == ("UNRESOLVED_SCOPE", (), ())
    assert audit(BASE, (KEY[0], "r3", *KEY[2:])) == ("MISSING_COMPARABLE", (), ())
    assert audit((Row("p0", KEY, "catalogue", None),), KEY) == ("MISSING_COMPARABLE", (), ())
    print("PASS: exact synthetic SKU/version/quantity/unit/scope, weaker contradiction, equal-rank conflict, missing stays unknown")
    print("No real 2804 specifications, compatibility, proof of source, procurement or operational claims.")


if __name__ == "__main__":
    verify()
