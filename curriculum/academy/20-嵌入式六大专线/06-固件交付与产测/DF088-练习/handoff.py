"""Paper-only candidate composition. No data access, actual permission, or sending."""
from dataclasses import dataclass, field

FIELDS = {
    ("repair-lab", "fault-review"): ("family", "symptom", "evidence"),
    ("quality-team", "trend-code-review"): ("symptom", "evidence"),
}
FAMILIES = ("robot-family-a", "robot-family-b")
SYMPTOMS = ("response", "alignment", "power_indication")
STATES = ("reported", "locally_observed", "unresolved")


@dataclass(frozen=True)
class Case:
    internal: str
    revision: int
    family: str
    symptom: str
    evidence: str
    private: tuple[str, ...] = field(repr=False)


@dataclass(frozen=True)
class Permit:
    internal: str
    revision: int
    audience: str
    purpose: str
    start: int
    end: int


def label(x):
    return type(x) is str and bool(x) and x == x.strip()


def counter(x):
    return type(x) is int and x >= 0


def draft(case, permit, audience, purpose, now):
    if (not isinstance(case, Case) or not label(case.internal)
            or not counter(case.revision) or case.family not in FAMILIES
            or case.symptom not in SYMPTOMS or case.evidence not in STATES
            or not label(audience) or not label(purpose) or not counter(now)):
        raise ValueError("invalid synthetic handoff input")
    if permit is None:
        return "blocked", ()
    if (not isinstance(permit, Permit) or not label(permit.internal)
            or not counter(permit.revision) or not label(permit.audience)
            or not label(permit.purpose) or not counter(permit.start)
            or not counter(permit.end) or not permit.start < permit.end):
        raise ValueError("invalid synthetic handoff input")
    allowed = FIELDS.get((audience, purpose))
    if (not allowed or (permit.internal, permit.revision) != (case.internal, case.revision)
            or (permit.audience, permit.purpose) != (audience, purpose)
            or not permit.start <= now < permit.end):
        return "blocked", ()
    return "candidate", tuple((k, getattr(case, k)) for k in allowed)
