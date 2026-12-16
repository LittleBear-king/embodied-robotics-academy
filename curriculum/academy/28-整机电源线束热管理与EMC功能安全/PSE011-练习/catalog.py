"""Catalogue applicability on fictional classroom cards, no actual product inputs."""
from dataclasses import dataclass, replace
from itertools import product
import sqlite3


@dataclass(frozen=True)
class Card:
    label: str
    edition: str
    kind: str
    unit: str
    basis: str
    level: tuple[int,int]
    finish: tuple[int,int]
    value: int


PARAM = Card("counter-card", "demo-1", "lower-bound", "paper-token", "rule-a",
             (1,3), (2,4), 7)
REQUEST = Card("counter-card", "demo-1", "lower-bound", "paper-token", "rule-a",
               (2,3), (3,4), 6)


def support(card):
    return set(product(range(card.level[0],card.level[1]+1),
                       range(card.finish[0],card.finish[1]+1)))


def compare_sets(src,q):
    a,b=support(src),support(q)
    return len(a&b),len(b),len(b-a)


def compare_sql(src,q):
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
          CREATE TABLE source(level INTEGER, finish INTEGER, PRIMARY KEY(level,finish));
          CREATE TABLE request(level INTEGER, finish INTEGER, PRIMARY KEY(level,finish));
        """)
        for label,card in (("source",src),("request",q)):
            levels=range(card.level[0],card.level[1]+1)
            finishes=range(card.finish[0],card.finish[1]+1)
            db.executemany(f"INSERT INTO {label} VALUES (?,?)",
                           ((x,y) for x in levels for y in finishes))
        inter=db.execute(
          "SELECT COUNT(*) FROM request JOIN source USING(level,finish)").fetchone()[0]
        count=db.execute("SELECT COUNT(*) FROM request").fetchone()[0]
        absent=db.execute("""
          SELECT COUNT(*) FROM (
             SELECT level,finish FROM request EXCEPT SELECT level,finish FROM source
          )""").fetchone()[0]
        return inter,count,absent


def inspect(src,q):
    cards=(src,q)
    if any(not all(type(n) is int for n in (*c.level,*c.finish,c.value)) for c in cards):
        return "INVALID_PAPER_DATA"
    if any(c.level[0]>c.level[1] or c.finish[0]>c.finish[1] for c in cards):
        return "INVALID_PAPER_DATA"
    if (src.label,src.edition,src.basis)!=(q.label,q.edition,q.basis):
        return "CONTRACT_MISMATCH"
    if src.unit!=q.unit:
        return "DIMENSION_MISMATCH"
    if (src.kind,q.kind)!=("lower-bound","lower-bound"):
        return "SEMANTIC_KIND_MISMATCH"
    i,n,m=compare_sets(src,q)
    if (i,n,m)!=compare_sql(src,q) or i+m!=n:
        raise RuntimeError("independent support accounting disagreement")
    if m:
        return "PARTIAL_COVERAGE" if i else "NO_COVERAGE"
    return "CONTRIBUTING_PAPER_BOUND" if src.value>=q.value else "BOUND_TOO_WEAK"


cases=(
    ("valid-inclusive-edge", PARAM,REQUEST,"CONTRIBUTING_PAPER_BOUND"),
    ("wanted-frame-wider",PARAM,replace(REQUEST,level=(2,4)),"PARTIAL_COVERAGE"),
    ("disjoint-finish",PARAM,replace(REQUEST,finish=(5,6)),"NO_COVERAGE"),
    ("weak-source-bound",replace(PARAM,value=5),REQUEST,"BOUND_TOO_WEAK"),
    ("same-number-is-only-typical",replace(PARAM,kind="typical"),REQUEST,"SEMANTIC_KIND_MISMATCH"),
    ("wrong-epoch",replace(PARAM,edition="demo-0"),REQUEST,"CONTRACT_MISMATCH"),
    ("different-definition",replace(PARAM,basis="rule-b"),REQUEST,"CONTRACT_MISMATCH"),
    ("different-dimension",replace(PARAM,unit="paper-token/per-moment"),REQUEST,"DIMENSION_MISMATCH"),
    ("reversed-range",PARAM,replace(REQUEST,finish=(6,5)),"INVALID_PAPER_DATA"),
)
for name,src,q,expected in cases:
    state=inspect(src,q)
    if state!=expected:
        raise RuntimeError(f"{name}: {state} vs {expected}")
    print(f"{name}: {state}")

S1=replace(PARAM,level=(1,1),finish=(1,1))
S2=replace(PARAM,level=(3,3),finish=(1,1))
wanted=replace(REQUEST,level=(1,3),finish=(1,1))
claimed=replace(PARAM,level=(1,3),finish=(1,1))
if support(wanted)- (support(S1)|support(S2)) != {(2,1)} or support(wanted)-support(claimed):
    raise RuntimeError("outer box does not prove full support")
print("two paper points: outer box covers all three labels, documented union misses (2,1)")
