"""Closed, entirely synthetic two-board evidence matrix."""
from dataclasses import dataclass

CELLS = (("pine","start"),("pine","return"),("sand","start"),("sand","return"))
DRIVER = "abstract-one"
BOARD_SCHEMA = {"pine":"p1","sand":"s1"}

@dataclass(frozen=True)
class Receipt:
    board: str
    scene: str
    driver: str
    schema: str
    kind: str
    met: bool

def matrix(records):
    if type(records) is not tuple:
        raise ValueError("immutable receipts required")
    seen = {}
    for row in records:
        if type(row) is not Receipt:
            raise ValueError("incorrect receipt type")
        cell = (row.board, row.scene)
        if cell not in CELLS or row.driver != DRIVER or row.schema != BOARD_SCHEMA[row.board]:
            raise ValueError("identity mismatch")
        kinds = ("rejection",) if cell == ("sand","return") else ("static","normal","rejection")
        if row.kind not in kinds or type(row.met) is not bool:
            raise ValueError("wrong evidence contract")
        key = (*cell,row.kind)
        if key in seen:
            raise ValueError("duplicate evidence kind for identical cell")
        seen[key] = row.met
    rows = []
    for cell in CELLS:
        excluded = cell == ("sand","return")
        kinds = ("rejection",) if excluded else ("static","normal","rejection")
        absent = tuple(kind for kind in kinds if (*cell,kind) not in seen)
        failed = tuple(kind for kind in kinds if seen.get((*cell,kind)) is False)
        if failed:
            result = "failed"
        elif absent:
            result = "excluded_unchecked" if excluded else "pending"
        else:
            result = "excluded_verified" if excluded else "offline_pass"
        rows.append((cell,result,absent,failed))
    aggregate = ("address_failures" if any(row[3] for row in rows)
                 else "await_evidence" if any(row[2] for row in rows) else "ready_for_offline_review")
    return aggregate, tuple(rows)
