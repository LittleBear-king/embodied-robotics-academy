"""Exact, synthetic, offline comparison, not a physical test."""
from dataclasses import dataclass

SUBJECTS = ("A","B")
PATHS = ("R","F")

@dataclass(frozen=True)
class Cell:
    subject: str
    path: str
    value: int

def paper(a,b,offset):
    return (Cell("A","R",a), Cell("A","F",a+offset),
            Cell("B","R",b), Cell("B","F",b+offset))

def inspect(rows):
    cells = {}
    for row in rows:
        key = row.subject,row.path
        if (row.subject not in SUBJECTS or row.path not in PATHS
            or key in cells or type(row.value) is not int):
            return "invalid"
        cells[key] = row.value
    if len(cells) != 4:
        return "missing"
    d1,d2 = (cells[s,"F"]-cells[s,"R"] for s in SUBJECTS)
    if d1 != d2:
        return "nonadditive"
    result = []
    for s in SUBJECTS:
        if not 5 <= cells[s,"R"] <= 10:
            result.append("subject")
        elif not 5 <= cells[s,"F"] <= 10:
            result.append("path-only")
        else:
            result.append("inside")
    return d1,tuple(result)
