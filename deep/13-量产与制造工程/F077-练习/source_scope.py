"""Inert sourcing and notification evidence only; no suppliers, requests or real lot action."""
from dataclasses import dataclass

SOURCES = frozenset(("paper-old", "paper-new"))


@dataclass(frozen=True)
class Piece:
    identity: str
    independent_origin: str | None
    cosmetic_label: str


def review(notice, declared_scope, pieces):
    if not pieces or len({x.identity for x in pieces}) != len(pieces):
        return "INVALID_PAPER_LEDGER"
    known = {x.independent_origin for x in pieces if x.independent_origin in SOURCES}
    # A known contrary witness is not erased by a later missing entry.
    if len(known) > 1:
        return "MIXED_SOURCE_PAPER_VETO"
    if notice is None or declared_scope is None or any(x.independent_origin is None for x in pieces):
        return "UNKNOWN_PAPER_EVIDENCE"
    if notice != "paper-notice-current" or declared_scope not in SOURCES:
        return "NO_CURRENT_PAPER_SCOPE"
    if known != {declared_scope} or any(x.independent_origin not in SOURCES for x in pieces):
        return "PAPER_SOURCE_MISMATCH"
    return "PAPER_SINGLE_SOURCE_ONLY"


def verify():
    n = "paper-notice-current"
    scope = "paper-new"
    old = Piece("a", "paper-old", "label-new")
    new = Piece("b", "paper-new", "label-new")
    blank = Piece("c", None, "label-new")
    new2 = Piece("d", "paper-new", "label-new")
    X = "MIXED_SOURCE_PAPER_VETO"
    cases = (
        (n, scope, (new, new2), "PAPER_SINGLE_SOURCE_ONLY"),
        (n, scope, (old, new), X),
        (n, scope, (old, blank, new), X),
        (n, scope, (old,), "PAPER_SOURCE_MISMATCH"),
        (n, scope, (new, blank), "UNKNOWN_PAPER_EVIDENCE"),
        (None, scope, (new,), "UNKNOWN_PAPER_EVIDENCE"),
        ("paper-notice-historic", scope, (new,), "NO_CURRENT_PAPER_SCOPE"),
        (n, scope, (new, new), "INVALID_PAPER_LEDGER"),
    )
    for notice, expected_scope, records, expected in cases:
        assert review(notice, expected_scope, records) == expected
        assert review(notice, expected_scope, records[::-1]) == expected
    print("PASS: independently stated matrix, matching labels do not erase mixed origins or missing evidence")
    print("Paper veto only; no real parties, inventory, operations, purchase or disposition.")


if __name__ == "__main__":
    verify()
