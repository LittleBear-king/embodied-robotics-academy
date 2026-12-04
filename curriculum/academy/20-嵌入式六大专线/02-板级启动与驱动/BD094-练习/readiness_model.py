"""Only dimensionless fictional ticks, never a physical power interface."""
from dataclasses import dataclass

NODES = ("source","load")
POINT = "paper-mark"

@dataclass(frozen=True)
class Reading:
    run: str
    point: str
    node: str
    low: int
    high: int

def evaluate(run, config, rows, reported_flag=None):
    if (type(run) is not str or not run or config not in ("match","different","unknown")
            or type(rows) is not tuple or reported_flag not in (None,"good","not_good")):
        raise ValueError("out-of-contract teaching input")
    bound = {}
    for row in rows:
        if (type(row) is not Reading or row.run != run or row.point != POINT
                or row.node not in NODES or row.node in bound
                or type(row.low) is not int or type(row.high) is not int
                or not 6 <= row.low <= row.high <= 14):
            raise ValueError("invalid or mixed synthetic observation")
        bound[row.node] = row
    def mark(node):
        row = bound.get(node)
        if row is None:
            return "missing"
        if row.high < 8 or row.low > 12:
            return "outside"
        if row.low >= 8 and row.high <= 12:
            return "inside"
        return "crosses"
    marks = tuple(mark(node) for node in NODES)
    if config == "different" or "outside" in marks:
        result = "counterevidence"
    elif config == "unknown" or marks != ("inside","inside"):
        result = "await_evidence"
    else:
        result = "paper_evidence_complete"
    return result, config, marks, reported_flag
