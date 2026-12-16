"""Fictional reserve cards and context labels; no battery, calibration, or hardware."""
from dataclasses import dataclass, replace
from itertools import product


CAP = 8
OFFSETS = {"room-a": 1, "room-b": 4}


@dataclass(frozen=True)
class Ledger:
    initial: tuple[int, ...]
    used: tuple[int, ...]
    epoch: str = "paper-one"
    unit: str = "paper-token"


@dataclass(frozen=True)
class Marker:
    reading: int
    contexts: tuple[str, ...]
    epoch: str = "paper-one"
    unit: str = "symbol-mark"


def possible_with_inverse(book, mark):
    balance = {a-b for a in book.initial for b in book.used if 0<=a-b<=CAP}
    inverse = {mark.reading-OFFSETS[c] for c in mark.contexts}
    return tuple(sorted(balance & inverse))


def possible_with_worlds(book, mark):
    worlds = product(book.initial, book.used, mark.contexts)
    return tuple(sorted({a-b for a,b,c in worlds
                        if 0<=a-b<=CAP and a-b+OFFSETS[c]==mark.reading}))


def inspect(book,mark):
    if book.epoch!=mark.epoch or book.epoch!="paper-one":
        return "EPOCH_MISMATCH"
    if (book.unit,mark.unit)!=("paper-token","symbol-mark"):
        return "DIMENSION_MISMATCH"
    if not book.initial or not book.used or not mark.contexts:
        return "PAPER_INPUT_MISSING"
    if (any(type(v) is not int for v in (*book.initial,*book.used,mark.reading))
        or any(not 0<=v<=CAP for v in book.initial)
        or any(v<0 for v in book.used)
        or any(c not in OFFSETS for c in mark.contexts)):
        return "PAPER_MODEL_MISMATCH"
    a,b=possible_with_inverse(book,mark),possible_with_worlds(book,mark)
    if a!=b:
        raise RuntimeError("forward/backward derivation differs")
    if not a:
        return "CONFLICT_NO_PAPER_WORLD"
    return a


FULL = Ledger(tuple(range(CAP+1)),(0,))
TIGHT = Ledger((5,6),(1,2,3))
BOTH = Marker(5,("room-a","room-b"))
SET = (
    ("same-mark-room-a",FULL,replace(BOTH,contexts=("room-a",)),(4,)),
    ("same-mark-room-b",FULL,replace(BOTH,contexts=("room-b",)),(1,)),
    ("unknown-room-keeps-holes",FULL,BOTH,(1,4)),
    ("matched-paper-ledger-tightens",TIGHT,BOTH,(4,)),
    ("contradictory-paper-sources",TIGHT,replace(BOTH,contexts=("room-b",)),"CONFLICT_NO_PAPER_WORLD"),
    ("epoch-restart",TIGHT,replace(BOTH,epoch="paper-two"),"EPOCH_MISMATCH"),
    ("wrong-reading-unit",TIGHT,replace(BOTH,unit="paper-token"),"DIMENSION_MISMATCH"),
    ("no-context-card",TIGHT,replace(BOTH,contexts=()),"PAPER_INPUT_MISSING"),
    ("unrecognized-context",TIGHT,replace(BOTH,contexts=("other",)),"PAPER_MODEL_MISMATCH"),
)
for name,book,obs,expected in SET:
    out=inspect(book,obs)
    if out!=expected:
        raise RuntimeError(f"{name}: {out} != {expected}")
    print(f"{name}: {out}")
