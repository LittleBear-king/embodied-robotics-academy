"""Compares invented paper counters. No external records, hardware, or network."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
import sqlite3


@dataclass(frozen=True)
class Card:
    version: str
    epoch: str
    window: str
    block: str
    arm: str
    counter: int

    def key(self):
        return self.version, self.epoch, self.window, self.block


def card(block, arm, counter, version="v1", epoch="e1", window="w1"):
    return Card(version, epoch, window, block, arm, counter)


PAIRED = tuple(
    card(block, arm, y)
    for block, a, b in (("p1", 8, 10), ("p2", 10, 12), ("p3", 6, 7), ("p4", 8, 11))
    for arm, y in (("A", a), ("B", b))
)
MISSING = (card("x1", "A", 44),)
CROSS_VERSION = (
    card("x2", "A", 8), card("x2", "B", 9, version="v2"),
)
CROSS_EPOCH = (
    card("x3", "A", 2), card("x3", "B", 3, epoch="e2"),
)
CROSS_WINDOW = (
    card("x4", "A", 0), card("x4", "B", 1, window="w2"),
)
DUPLICATE = (card("p2", "B", 12),)


def python_eval(rows):
    buckets = defaultdict(lambda: defaultdict(list))
    for r in rows:
        buckets[r.key()][r.arm].append(r.counter)
    result = []
    for key, arms in sorted(buckets.items()):
        a, b = arms["A"], arms["B"]
        status = "REPEAT" if len(a) > 1 or len(b) > 1 else (
            "PAIR" if a and b else "MISSING"
        )
        result.append((key, status, b[0] - a[0] if status == "PAIR" else None))
    return tuple(result)


def sql_eval(rows):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE cards(v TEXT,e TEXT,w TEXT,k TEXT,arm TEXT,y INTEGER)")
        db.executemany("INSERT INTO cards VALUES(?,?,?,?,?,?)",
                       ((*r.key(), r.arm, r.counter) for r in rows))
        out = db.execute("""
          WITH counts AS (
            SELECT v,e,w,k,
              SUM(CASE arm WHEN 'A' THEN 1 ELSE 0 END) AS na,
              SUM(CASE arm WHEN 'B' THEN 1 ELSE 0 END) AS nb,
              MAX(CASE arm WHEN 'A' THEN y END) AS a,
              MAX(CASE arm WHEN 'B' THEN y END) AS b
            FROM cards GROUP BY v,e,w,k
          )
          SELECT v,e,w,k,
            CASE WHEN na>1 OR nb>1 THEN 'REPEAT'
                 WHEN na=1 AND nb=1 THEN 'PAIR' ELSE 'MISSING' END,
            CASE WHEN na=1 AND nb=1 THEN b-a ELSE NULL END
          FROM counts ORDER BY v,e,w,k
        """).fetchall()
    return tuple((tuple(x[:4]), x[4], x[5]) for x in out)


def check(label, rows, expected_deltas, expected_states):
    if any(x.arm not in {"A", "B"} or type(x.counter) is not int or x.counter < 0
           or not all(x.key()) for x in rows):
        raise ValueError("malformed card")
    left, right = python_eval(rows), sql_eval(rows)
    if left != right:
        raise RuntimeError(f"{label}: track mismatch")
    states = tuple(sum(s == which for _, s, _ in left)
                   for which in ("PAIR", "MISSING", "REPEAT"))
    deltas = tuple(d for _, s, d in left if s == "PAIR")
    if (deltas, states) != (expected_deltas, expected_states):
        raise RuntimeError(f"{label}: unexpected fixture outcome")
    mean = Fraction(sum(deltas), len(deltas)) if deltas else "UNDEFINED"
    print(f"{label}: pair/missing/repeat={states}; differences={deltas}; mean={mean}")


check("baseline", PAIRED, (2, 2, 1, 3), (4, 0, 0))
check("unmatched-outlier", PAIRED + MISSING, (2, 2, 1, 3), (4, 1, 0))
wide = PAIRED + MISSING
group = lambda arm: tuple(c.counter for c in wide if c.arm == arm)
a_values, b_values = group("A"), group("B")
raw = Fraction(sum(b_values), len(b_values)) - Fraction(sum(a_values), len(a_values))
if raw != Fraction(-26, 5):
    raise RuntimeError("sign reversal negative control")
print(f"unpaired-negative-control: signed B-A={raw}; matched B-A=2")
check("cross-version", PAIRED + CROSS_VERSION, (2, 2, 1, 3), (4, 2, 0))
check("cross-epoch", PAIRED + CROSS_EPOCH, (2, 2, 1, 3), (4, 2, 0))
check("cross-window", PAIRED + CROSS_WINDOW, (2, 2, 1, 3), (4, 2, 0))
check("repeated-arm", PAIRED + DUPLICATE, (2, 1, 3), (3, 0, 1))
check("zero-pairs", MISSING, (), (0, 1, 0))
