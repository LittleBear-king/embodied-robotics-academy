"""Symbolic descriptions only: no addresses, peripherals, or firmware."""
from dataclasses import dataclass

TABLE={"a":("entry-a","table-a","handler-a"),
       "b":("entry-b","table-b","handler-b")}
ROLES=("entry","table","receipt")

@dataclass(frozen=True)
class Card:
    role: str
    name: str
    tick: int
    run: str

def audit(expected,records):
    if expected not in TABLE:
        raise ValueError("unknown paper image")
    cards={}
    for r in records:
        if r.run!="workbook":
            continue
        if r.role not in ROLES or type(r.tick) is not int or r.tick<0:
            raise ValueError("bad evidence")
        i=ROLES.index(r.role)
        if r.name not in {row[i] for row in TABLE.values()}:
            raise ValueError("unknown role label")
        if r.role in cards and cards[r.role]!=r:
            raise ValueError("conflict")
        cards[r.role]=r
    entry,table,receipt=(cards.get(k) for k in ROLES)
    route=None
    if table and receipt and table.tick<receipt.tick:
        row=next(row for row in TABLE.values() if row[1]==table.name)
        route=receipt.name==row[2]
    return (entry.name==TABLE[expected][0] if entry else None,
            table.name==TABLE[expected][1] if table else None,route)
