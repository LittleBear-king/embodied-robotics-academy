"""A sealed toy bookkeeping fixture; labels and integer tokens are not hardware ratings."""
from collections import defaultdict
from dataclasses import dataclass, replace
import sqlite3


ROLES = {"dispatch", "reserve", "motion", "compute", "loss-note"}
CONTRACTS = {
    "issue": ("reserve", "dispatch", "custodian"),
    "simulate-motion": ("dispatch", "motion", "motion-owner"),
    "simulate-compute": ("dispatch", "compute", "compute-owner"),
    "paper-loss": ("dispatch", "loss-note", "accounting-owner"),
}
EPOCH = "paper-e1"
WINDOW = "paper-window-1"


@dataclass(frozen=True)
class Note:
    channel: str
    origin: str
    destination: str
    owner: str
    epoch: str
    window: str
    tokens: int


BASE = (
    Note("issue", "reserve", "dispatch", "custodian", EPOCH, WINDOW, 10),
    Note("simulate-motion", "dispatch", "motion", "motion-owner", EPOCH, WINDOW, 6),
    Note("simulate-compute", "dispatch", "compute", "compute-owner", EPOCH, WINDOW, 3),
    Note("paper-loss", "dispatch", "loss-note", "accounting-owner", EPOCH, WINDOW, 1),
)
DECLARED = {"reserve": -10, "dispatch": 0, "motion": 6, "compute": 3, "loss-note": 1}


def as_legs(n):
    return (n.origin, -n.tokens), (n.destination, n.tokens)


def python_account(notes):
    value = defaultdict(int, {r: 0 for r in ROLES})
    for note in notes:
        for r, x in as_legs(note):
            value[r] += x
    return dict(value)


def sqlite_account(notes):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE transfers (src,dst,amount)")
        db.executemany("INSERT INTO transfers VALUES (?,?,?)",
                       ((n.origin, n.destination, n.tokens) for n in notes))
        return {**dict.fromkeys(ROLES, 0), **dict(db.execute("""
          SELECT role, SUM(delta) FROM (
            SELECT dst AS role, amount AS delta FROM transfers
              UNION ALL SELECT src, -amount FROM transfers
          ) GROUP BY role
        """))}


def audit(notes):
    if len({n.channel for n in notes}) != len(notes):
        return "DUPLICATE_CHANNEL"
    if {n.channel for n in notes} != CONTRACTS.keys():
        return "INCOMPLETE_CHANNEL_SET"
    for n in notes:
        if (n.epoch, n.window) != (EPOCH, WINDOW):
            return "WRONG_SCOPE"
        if type(n.tokens) is not int or n.tokens < 0:
            return "INVALID_PAPER_AMOUNT"
        if (n.origin, n.destination, n.owner) != CONTRACTS[n.channel]:
            return "RESPONSIBILITY_MISMATCH"
    p, q = python_account(notes), sqlite_account(notes)
    if p != q or sum(p.values()) != 0:
        raise RuntimeError("dual accounting disagreement")
    return "PAPER_LEDGER_MATCH" if p == DECLARED else "LOCAL_LEDGER_MISMATCH"


a, b, c, d = BASE
CASES = (
    ("baseline", BASE, "PAPER_LEDGER_MATCH"),
    ("globally-zero-but-local-wrong", (a, b, replace(c, tokens=2), d), "LOCAL_LEDGER_MISMATCH"),
    ("unassigned-owner", (a, b, replace(c, owner="unassigned"), d), "RESPONSIBILITY_MISMATCH"),
    ("readback-is-not-transfer", (a, b, c, replace(d, destination="observer")),
     "RESPONSIBILITY_MISMATCH"),
    ("do-not-mix-epochs", (a, b, c, replace(d, epoch="paper-e2")), "WRONG_SCOPE"),
    ("one-note-missing", (a, b, c), "INCOMPLETE_CHANNEL_SET"),
    ("one-note-duplicated", BASE + (d,), "DUPLICATE_CHANNEL"),
)
for name, notes, expected in CASES:
    result = audit(notes)
    if result != expected:
        raise RuntimeError(f"{name}: {result} != {expected}")
    print(f"{name}: {result}")
