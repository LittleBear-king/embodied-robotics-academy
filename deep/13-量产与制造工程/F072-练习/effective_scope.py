"""Paper effectivity comparison only; no real inventory, change, release or production."""
from dataclasses import dataclass
from datetime import date

CUT = date(2040, 2, 3)
LOTS = {"L-OLD": "old", "L-NEW": "new"}
PAIRS = {"old": ("O1", "O2"), "new": ("N1", "N2")}


@dataclass(frozen=True)
class Row:
    when: date | None
    lot: str | None
    observed: tuple[str, str] | None


def predict(row, policy):
    date_side = None if row.when is None else ("new" if row.when >= CUT else "old")
    lot_side = LOTS.get(row.lot)
    if policy == "DATE_ONLY":
        return date_side
    if policy == "LOT_ONLY":
        return lot_side
    if policy == "MATCH_BOTH":
        if date_side is None or lot_side is None:
            return None
        return date_side if date_side == lot_side else "CONFLICT"
    raise ValueError("unknown simulated policy")


def adjudicate(row, policy):
    track = predict(row, policy)
    if track == "CONFLICT":
        return "CUTOVER_CONFLICT"
    if track is None or row.observed is None:
        return "UNRESOLVED"
    return "PAPER_MATCH" if row.observed == PAIRS[track] else "CONFIG_DOES_NOT_MATCH"


def verify():
    early, late = date(2040, 2, 2), date(2040, 2, 4)
    rows = (
        Row(early, "L-OLD", ("O1", "O2")),
        Row(CUT, "L-NEW", ("N1", "N2")),
        Row(late, "L-OLD", ("O1", "O2")),
        Row(early, "L-NEW", ("N1", "N2")),
        Row(late, "L-NEW", ("N1", "O2")),
        Row(late, None, ("N1", "N2")),
        Row(None, "L-OLD", ("O1", "O2")),
        Row(late, "L-NEW", None),
    )
    # Precomputed policy-by-row review matrix, independent of algorithm control flow.
    expected = (
        ("PAPER_MATCH",)*3,
        ("PAPER_MATCH",)*3,
        ("CONFIG_DOES_NOT_MATCH", "PAPER_MATCH", "CUTOVER_CONFLICT"),
        ("CONFIG_DOES_NOT_MATCH", "PAPER_MATCH", "CUTOVER_CONFLICT"),
        ("CONFIG_DOES_NOT_MATCH",)*3,
        ("PAPER_MATCH", "UNRESOLVED", "UNRESOLVED"),
        ("UNRESOLVED", "PAPER_MATCH", "UNRESOLVED"),
        ("UNRESOLVED",)*3,
    )
    actual = tuple(tuple(adjudicate(row, p) for p in ("DATE_ONLY","LOT_ONLY","MATCH_BOTH")) for row in rows)
    assert actual == expected
    assert predict(Row(CUT, "L-OLD", ("O1", "O2")), "MATCH_BOTH") == "CONFLICT"
    print("PASS: 8x3 independently stated paper outcomes, inclusive date, mixed configuration, missing and conflicts")
    print("Fictional records; no changes, inventory movement, actual manufacturing or release.")


if __name__ == "__main__":
    verify()
