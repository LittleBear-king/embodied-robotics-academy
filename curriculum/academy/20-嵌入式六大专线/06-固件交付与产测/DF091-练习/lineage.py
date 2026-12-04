"""Three-way scope for fictional cards, without file or hardware I/O."""
from dataclasses import dataclass

LOTS = ("A", "B")
CONFIGS = ("x", "y")

@dataclass(frozen=True)
class Row:
    unit: str
    lot: str | None
    config: str | None

CARDS = tuple(
    Row(f"{i:02d}", lot, config)
    for i, (lot, config) in enumerate(
        (
            ("A", "x"), ("A", "x"), ("A", None), (None, "x"),
            ("A", "y"), ("B", "x"), ("B", "y"), ("B", "y"),
            (None, None), ("B", None),
        ), 1,
    )
)

def scope(records, lot, config):
    if lot not in LOTS or config not in CONFIGS:
        raise ValueError("unknown selector")
    by_unit = {}
    for r in records:
        if not r.unit or r.lot not in (*LOTS, None) or r.config not in (*CONFIGS, None):
            raise ValueError("invalid row")
        if r.unit in by_unit and by_unit[r.unit] != r:
            raise ValueError("conflicting rows for one unit")
        by_unit[r.unit] = r
    yes, no, unknown = [], [], []
    for unit, row in sorted(by_unit.items()):
        if row.lot not in (lot, None) or row.config not in (config, None):
            no.append(unit)
        elif row.lot is None or row.config is None:
            unknown.append(unit)
        else:
            yes.append(unit)
    return tuple(yes), tuple(no), tuple(unknown)
