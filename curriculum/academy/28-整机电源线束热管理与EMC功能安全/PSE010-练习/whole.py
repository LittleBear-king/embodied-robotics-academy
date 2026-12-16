"""Invented teaching ticket budgets; no device specifications or operation."""
from dataclasses import dataclass, replace
import sqlite3


@dataclass(frozen=True)
class Note:
    world: str
    responsibility: str
    tokens: int
    epoch: str = "paper-e1"
    duration: str = "one-paper-window"
    unit: str = "virtual-ticket"


WORLDS = {"quiet-paper", "busy-paper"}
SETUP = {
    "supply": 1,
    "motion": -1,
    "compute": -1,
    "shared-service": -1,
}
FIXED = tuple(Note(w,r,n) for w, amounts in (
    ("quiet-paper",(16,7,4,2)),("busy-paper",(25,12,7,3)))
    for r,n in zip(SETUP,amounts,strict=True))


def validate(rows):
    seen=set()
    for x in rows:
        if (x.epoch,x.duration,x.unit)!=("paper-e1","one-paper-window","virtual-ticket"):
            return "SCOPE_OR_DIMENSION_MISMATCH"
        if not (x.world in WORLDS and x.responsibility in SETUP and
                type(x.tokens) is int and x.tokens>=0):
            return "UNKNOWN_OR_INVALID_RECORD"
        key=(x.world,x.responsibility)
        if key in seen:
            return "DUPLICATE_PAPER_RESPONSIBILITY"
        seen.add(key)
    if seen!={(w,r) for w in WORLDS for r in SETUP}:
        return "INCOMPLETE_BUDGET_NOT_ZERO"
    return None


def direct(rows):
    out=[]
    for w in sorted(WORLDS):
        values={x.responsibility:x.tokens for x in rows if x.world==w}
        available=values["supply"]
        used=sum(n for r,n in values.items() if SETUP[r]<0)
        out.append((w,available,used,available-used))
    return tuple(out)


def query(rows):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE n(world, role, tokens)")
        db.executemany("INSERT INTO n VALUES(?,?,?)",((x.world,x.responsibility,x.tokens) for x in rows))
        out=db.execute("""
        WITH sums AS (
          SELECT world,
            SUM(CASE role WHEN 'supply' THEN tokens ELSE 0 END) AS s,
            SUM(CASE role WHEN 'supply' THEN 0 ELSE tokens END) AS d
          FROM n GROUP BY world
        )
        SELECT world,s,d,s-d FROM sums ORDER BY world
        """).fetchall()
    return tuple(out)


def inspect(rows):
    first=validate(rows)
    if first:
        return first
    a,b=direct(rows),query(rows)
    if a!=b:
        raise RuntimeError("independent aggregation disagree")
    margins=[m for _,_,_,m in a]
    supplies=[s for _,s,_,_ in a]
    demands=[d for _,_,d,_ in a]
    return (a,(min(margins),max(margins)),
            (min(supplies)-max(demands),max(supplies)-min(demands)))


valid=inspect(FIXED)
expected=((("busy-paper",25,22,3),("quiet-paper",16,13,3)),(3,3),(-6,12))
if valid!=expected:
    raise RuntimeError("finite paper fixture wrong")
print(f"joined-worlds: {valid}")
for label, rows, wanted in (
    ("missing-shared-role",FIXED[:-1],"INCOMPLETE_BUDGET_NOT_ZERO"),
    ("repeat-shared-role",FIXED+(FIXED[-1],),"DUPLICATE_PAPER_RESPONSIBILITY"),
    ("wrong-epoch",FIXED[:-1]+(replace(FIXED[-1],epoch="paper-e2"),),"SCOPE_OR_DIMENSION_MISMATCH"),
    ("wrong-duration",FIXED[:-1]+(replace(FIXED[-1],duration="other"),),"SCOPE_OR_DIMENSION_MISMATCH"),
    ("wrong-dimension",FIXED[:-1]+(replace(FIXED[-1],unit="ticket/tick"),),"SCOPE_OR_DIMENSION_MISMATCH"),
    ("alias-must-be-declared",FIXED+(Note("quiet-paper","shared-service-copy",2),),
     "UNKNOWN_OR_INVALID_RECORD"),
):
    state=inspect(rows)
    if state!=wanted:
        raise RuntimeError(label + ": unexpected result")
    print(f"{label}: {state}")
negative=inspect(tuple(replace(x,tokens=20) if (x.world,x.responsibility)==("busy-paper","supply")
                       else x for x in FIXED))
if negative[1]!=(-2,3):
    raise RuntimeError("a negative feasible world must not be averaged away")
print(f"negative-one-world: margins={negative[1]}")
