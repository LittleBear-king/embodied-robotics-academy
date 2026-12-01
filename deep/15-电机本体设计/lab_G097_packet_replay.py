"""Inert packet acceptance criteria, dependency rework and replay; no real quality disposition."""
from dataclasses import dataclass

NEEDED = {"scope", "setup", "observations", "independent_review", "deviations"}
CURVES = {
    "outline": {"geometry"},
    "field": {"geometry", "magnetic"},
    "loss": {"geometry", "magnetic", "loss_model"},
    "heat": {"geometry", "magnetic", "loss_model", "thermal_scope"},
}
STATES = {"geometry": "g1", "magnetic": "m1", "loss_model": "l1", "thermal_scope": "t1"}


@dataclass(frozen=True)
class Artifact:
    role: str
    version: str
    note: str


def paper_packet(rows, expected_version):
    if len({r.role for r in rows}) != len(rows):
        return "CONFLICTING_ROLES"
    if {r.role for r in rows} != NEEDED:
        return "MISSING_REQUIRED_ROLES"
    if any(r.version != expected_version or not r.note.strip() for r in rows):
        return "INCOMPLETE_SCOPE_OR_ROLE"
    return "PAPER_ROLES_COMPLETE_ONLY"


def reuse(curve, old, new):
    keys = CURVES[curve]
    if any(old.get(k) is None or new.get(k) is None for k in keys):
        return "UNKNOWN"
    if any(old[k] != new[k] for k in keys):
        return "REWORK_DEPENDENCY_CHANGED"
    return "KEEP_IN_THIS_PAPER_SCOPE"


def verify():
    rows = [Artifact(k, "packet1", "paper record: " + k) for k in sorted(NEEDED)]
    assert paper_packet(rows, "packet1") == "PAPER_ROLES_COMPLETE_ONLY"
    assert paper_packet(rows[:-1], "packet1") == "MISSING_REQUIRED_ROLES"
    assert paper_packet(rows + rows[:1], "packet1") == "CONFLICTING_ROLES"
    assert paper_packet(rows[1:] + [Artifact(rows[0].role, "packet0", "historic")], "packet1") == "INCOMPLETE_SCOPE_OR_ROLE"
    changed = STATES | {"loss_model": "l2"}
    independent = ("KEEP_IN_THIS_PAPER_SCOPE", "KEEP_IN_THIS_PAPER_SCOPE",
                   "REWORK_DEPENDENCY_CHANGED", "REWORK_DEPENDENCY_CHANGED")
    assert tuple(reuse(k, STATES, changed) for k in CURVES) == independent
    more = changed | {"thermal_scope": None}
    assert reuse("heat", STATES, more) == "UNKNOWN"
    assert reuse("loss", STATES, more) == "REWORK_DEPENDENCY_CHANGED"
    assert reuse("field", STATES, more) == "KEEP_IN_THIS_PAPER_SCOPE"
    assert paper_packet(rows, "packet1") == "PAPER_ROLES_COMPLETE_ONLY"  # Not proof of curve reuse.
    print("PASS: independent curve masks, complete paper roles not reusable evidence, change and unknown distinguished")
    print("Invented documents and claims only; no manufacturing, qualification, release or real data.")


if __name__ == "__main__":
    verify()
