"""Inert stage logic and mock stop witnesses; never a real release or operation."""
from dataclasses import dataclass

LOCAL = ("L1", "L2")
PILOT = ("P1", "P2", "P3")
ALL = LOCAL + PILOT


@dataclass(frozen=True)
class PaperRow:
    slot: str
    scope: str
    verdict: str | None


def review(ledger):
    if len({r.slot for r in ledger}) != len(ledger):
        return "INVALID_ROLE_DUPLICATE"
    if any(r.slot not in ALL or r.scope != "fixed-paper-r2" for r in ledger):
        return "PAPER_SCOPE_MISMATCH"
    found = {r.slot: r.verdict for r in ledger}
    if any(v not in (None, "okay", "stop") for v in found.values()):
        return "UNKNOWN_PAPER_CATEGORY"
    if "stop" in found.values():
        return "PAPER_STOP_WITNESS"
    if not all(found.get(k) == "okay" for k in LOCAL):
        return "LOCAL_EVIDENCE_INCOMPLETE"
    if not all(found.get(k) == "okay" for k in PILOT):
        return "PILOT_EVIDENCE_INCOMPLETE"
    return "PAPER_READY_FOR_REVIEW_NOT_RELEASE"


def row(slot, verdict="okay", scope="fixed-paper-r2"):
    return PaperRow(slot, scope, verdict)


def verify():
    case = {
        "empty": ([], "LOCAL_EVIDENCE_INCOMPLETE"),
        "skip": ([row(k) for k in PILOT], "LOCAL_EVIDENCE_INCOMPLETE"),
        "partial": ([row(k) for k in LOCAL + ("P1",)], "PILOT_EVIDENCE_INCOMPLETE"),
        "all": ([row(k) for k in ALL], "PAPER_READY_FOR_REVIEW_NOT_RELEASE"),
        "veto": ([row("P2", "stop"), row("L1", None)], "PAPER_STOP_WITNESS"),
        "old": ([row("P2", "stop", "historic")], "PAPER_SCOPE_MISMATCH"),
        "duplicate": ([row("L1"), row("L1", "stop")], "INVALID_ROLE_DUPLICATE"),
    }
    for rows, expected in case.values():
        assert review(rows) == review(rows[::-1]) == expected
    print("PASS: independent 7-case paper state table, no skipping, valid stop survives missing, actual release never emitted")
    print("Paper data only. No production, qualification, settings or operation.")


if __name__ == "__main__":
    verify()
