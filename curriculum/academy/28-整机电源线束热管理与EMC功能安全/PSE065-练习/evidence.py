"""Fictional paper mosaic records; no equipment, files, waveforms, or hardware I/O."""
from collections import defaultdict
from dataclasses import dataclass
import sqlite3


@dataclass(frozen=True)
class Card:
    version: str
    epoch: str
    endpoint: str
    role: str
    status: str
    source: str


EDGES = (
    ("v1", "e1", "A", "B"), ("v1", "e1", "B", "C"),
    ("v1", "e2", "A", "D"), ("v2", "e1", "B", "C"),
)
BASE = Card("v1", "e1", "C", "boundary-expected", "confirmed", "doc-p")
CARDS = (
    BASE, BASE,
    Card("v1", "e1", "C", "boundary-expected", "conflict", "doc-q"),
    Card("v1", "e2", "C", "boundary-expected", "confirmed", "doc-r"),
    Card("v1", "e1", "C", "boundary-other", "confirmed", "doc-s"),
)
SCOPE = ("C", "boundary-expected")


def python_track(version, epoch, cards):
    parent = {}

    def root(node):
        while node in parent:
            node = parent[node]
        return node

    for v, e, a, b in EDGES:
        if (v, e) == (version, epoch):
            u, w = root(a), root(b)
            if u != w:
                parent[w] = u
    known = root("A") == root(SCOPE[0])
    observations = defaultdict(set)
    for card in cards:
        if (card.version, card.epoch, card.endpoint, card.role) == (version, epoch, *SCOPE):
            observations[card.source].add(card.status)
    statuses = {s for group in observations.values() for s in group}
    return known, len(observations), "HOLD" if "conflict" in statuses else (
        "REGISTERED" if statuses == {"confirmed"} and known else "OPEN"
    )


def sqlite_track(version, epoch, cards):
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
            CREATE TABLE edges(version, epoch, left_node, right_node);
            CREATE TABLE cards(version, epoch, endpoint, role, status, source);
        """)
        db.executemany("INSERT INTO edges VALUES (?,?,?,?)", EDGES)
        db.executemany("INSERT INTO cards VALUES (?,?,?,?,?,?)",
                       ((c.version, c.epoch, c.endpoint, c.role, c.status, c.source) for c in cards))
        (known,) = db.execute("""
            WITH RECURSIVE scoped(a,b) AS (
              SELECT left_node,right_node FROM edges WHERE version=:v AND epoch=:e
              UNION SELECT right_node,left_node FROM edges WHERE version=:v AND epoch=:e
            ), traced(node) AS (
              SELECT 'A' UNION SELECT b FROM scoped JOIN traced ON a=node
            )
            SELECT EXISTS(SELECT 1 FROM traced WHERE node=:endpoint)
        """, {"v": version, "e": epoch, "endpoint": SCOPE[0]}).fetchone()
        count, conflicts = db.execute("""
            SELECT COUNT(DISTINCT source),
                   SUM(CASE WHEN status='conflict' THEN 1 ELSE 0 END)
            FROM cards WHERE version=? AND epoch=? AND endpoint=? AND role=?
        """, (version, epoch, *SCOPE)).fetchone()
        return bool(known), count, "HOLD" if conflicts else (
            "REGISTERED" if count and known else "OPEN"
        )


CASES = (
    ("internal-only", "v1", "e1", (), (True, 0, "OPEN")),
    ("bound-paper-card", "v1", "e1", CARDS[:1], (True, 1, "REGISTERED")),
    ("duplicate-no-extra-source", "v1", "e1", CARDS[:2], (True, 1, "REGISTERED")),
    ("conflict-keeps-hold", "v1", "e1", CARDS[:3], (True, 2, "HOLD")),
    ("different-epoch-and-role", "v1", "e1", CARDS[3:], (True, 0, "OPEN")),
    ("cross-scope-does-not-compose", "v2", "e1", CARDS[:1], (False, 0, "OPEN")),
    ("card-without-internal-chain", "v1", "e2", CARDS[3:4], (False, 1, "OPEN")),
)
for name, version, epoch, cards, expected in CASES:
    if any(c.status not in {"confirmed", "conflict"} or not c.source for c in cards):
        raise ValueError("malformed paper card")
    left = python_track(version, epoch, cards)
    right = sqlite_track(version, epoch, cards)
    if left != expected or right != expected:
        raise RuntimeError(f"{name}: {left!r}, {right!r} != {expected!r}")
    print(f"{name}: internal={int(left[0])} sources={left[1]} paper={left[2]}")
