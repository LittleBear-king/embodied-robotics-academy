"""Invented cards with symbolic units; no actual equipment, records, or external I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
import sqlite3


@dataclass(frozen=True)
class Card:
    role: str
    point: str
    epoch: str
    window: str
    tick: int
    direction: str
    unit: str
    value: int

    def key(self):
        return (self.point, self.epoch, self.window, self.tick, self.direction)


def card(role, tick, value):
    return Card(role, "paper-interface", "paper-e1", "paper-w1", tick, "into-paper-box",
                {"effort": "paper-E", "flow": "paper-F"}[role], value)


FIXED = (
    card("effort", 0, 1), card("effort", 1, 3),
    card("flow", 0, 2), card("flow", 1, 4),
)


def fold(pairs):
    pairs = tuple(pairs)
    if len(pairs) == 0:
        raise ValueError("no valid synchronous pairs")
    n = len(pairs)
    es, fs, products = (sum(x for x, _ in pairs), sum(y for _, y in pairs),
                        sum(x*y for x, y in pairs))
    mean_product = F(products, n)
    product_means = F(es, n)*F(fs, n)
    return (n, mean_product, product_means, mean_product-product_means)


def direct(rows):
    effort, flow = {}, {}
    for r in rows:
        m = effort if r.role == "effort" else flow
        if r.key() in m:
            return "DUPLICATE_SAMPLE_ROLE"
        m[r.key()] = r.value
    if effort.keys() != flow.keys():
        return "UNALIGNED_POINT_OR_TIME"
    if not effort:
        return "NO_SYNCHRONOUS_PAIR"
    return fold((effort[k], flow[k]) for k in sorted(effort))


def query(rows):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE cards(role,point,epoch,window,tick,direction,value)")
        db.executemany("INSERT INTO cards VALUES (?,?,?,?,?,?,?)",
                       ((r.role,*r.key(),r.value) for r in rows))
        if db.execute("""
          SELECT 1 FROM cards GROUP BY role,point,epoch,window,tick,direction HAVING COUNT(*)>1
        """).fetchone():
            return "DUPLICATE_SAMPLE_ROLE"
        n, es, fs, products = db.execute("""
          SELECT COUNT(*), SUM(a.value), SUM(b.value), SUM(a.value*b.value)
          FROM cards a JOIN cards b USING (point,epoch,window,tick,direction)
          WHERE a.role='effort' AND b.role='flow'
        """).fetchone()
        if n*2 != len(rows):
            return "UNALIGNED_POINT_OR_TIME"
        if n == 0:
            return "NO_SYNCHRONOUS_PAIR"
    mp, pm = F(products, n), F(es, n)*F(fs, n)
    return n, mp, pm, mp-pm


def audit(rows):
    dimensions = {"effort": "paper-E", "flow": "paper-F"}
    if any(dimensions.get(r.role) != r.unit for r in rows):
        return "DIMENSION_MISMATCH"
    if any(type(r.value) is not int or type(r.tick) is not int for r in rows):
        return "INVALID_SYMBOLIC_NUMBER"
    p, q = direct(rows), query(rows)
    if p != q:
        raise RuntimeError("SQLite and direct alignment produced different results")
    return p


a,b,c,d = FIXED
cases = (
    ("co-located-synchronous", FIXED, (2, F(7), F(6), F(1))),
    ("swap-soft-values-not-keys", (a,b,replace(c,value=4),replace(d,value=2)), (2,F(5),F(6),F(-1))),
    ("explicit-reverse-flow", (a,b,replace(c,value=-2),replace(d,value=-4)), (2,F(-7),F(-6),F(-1))),
    ("other-point", (a,b,c,replace(d,point="other-paper-point")), "UNALIGNED_POINT_OR_TIME"),
    ("other-epoch", (a,b,c,replace(d,epoch="paper-e2")), "UNALIGNED_POINT_OR_TIME"),
    ("other-window", (a,b,c,replace(d,window="paper-w2")), "UNALIGNED_POINT_OR_TIME"),
    ("other-tick", (a,b,c,replace(d,tick=2)), "UNALIGNED_POINT_OR_TIME"),
    ("other-direction-convention", (a,b,c,replace(d,direction="out-of-paper-box")), "UNALIGNED_POINT_OR_TIME"),
    ("wrong-unit", (a,b,c,replace(d,unit="paper-E")), "DIMENSION_MISMATCH"),
    ("dup-flow-sample", FIXED + (d,), "DUPLICATE_SAMPLE_ROLE"),
    ("empty-evidence", (), "NO_SYNCHRONOUS_PAIR"),
)
for name, evidence, expected in cases:
    observed = audit(evidence)
    if observed != expected:
        raise RuntimeError(f"{name} got {observed}, expected {expected}")
    text = ",".join(str(x) for x in observed) if isinstance(observed,tuple) else observed
    print(f"{name}: {text}")
