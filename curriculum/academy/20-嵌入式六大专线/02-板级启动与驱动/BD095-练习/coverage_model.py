"""Closed fictional points and load ranges; no hardware transport."""
from dataclasses import dataclass

POINTS = {"entry":"paper-ref-A","end":"paper-ref-B"}
BANDS = ("low","high")
PLAN = "paper-plan"

@dataclass(frozen=True)
class Record:
    name: str
    plan: str
    point: str
    reference: str
    expected: str
    bounds: tuple | None

def audit(records):
    if type(records) is not tuple:
        raise ValueError("immutable observations required")
    names = set()
    comment = []
    bins = {(point,band):0 for point in POINTS for band in BANDS}
    for row in records:
        if (type(row) is not Record or type(row.name) is not str or not row.name
                or row.name in names or row.plan != PLAN or row.point not in POINTS
                or row.reference != POINTS[row.point] or row.expected not in BANDS):
            raise ValueError("wrong identity, point or reference")
        names.add(row.name)
        if row.bounds is None:
            status = "missing"
        else:
            if type(row.bounds) is not tuple or len(row.bounds) != 2:
                raise ValueError("closed pair required")
            low,high = row.bounds
            if type(low) is not int or type(high) is not int or not 0 <= low <= high <= 3:
                raise ValueError("out-of-domain interval")
            actual = "low" if high <= 1 else "high" if low >= 2 else None
            if actual is None:
                status = "ambiguous"
            elif actual != row.expected:
                status = "wrong_band"
            else:
                status = "accepted"
                bins[row.point,actual] += 1
        comment.append((row.name,status))
    covered = tuple((cell,qty) for cell,qty in bins.items() if qty)
    missing = tuple(cell for cell,qty in bins.items() if not qty)
    return tuple(sorted(comment)), covered, missing
