"""Fictional triage vocabulary. No real personal data, claims, tickets, messages or returns."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Report:
    token: str
    observed: frozenset | None
    identity_bound: bool
    scope_valid: bool
    independent_note: bool = False


CATEGORIES = {"paper-link": ("REPORTED_LINK", "link-review-role"),
              "paper-motion": ("REPORTED_MOTION", "mechanism-review-role"),
              "paper-surface": ("REPORTED_SURFACE", "appearance-review-role")}


def summarize(r):
    if not (r.identity_bound and r.scope_valid) or r.observed is None or not r.observed:
        return "UNKNOWN_OR_UNBOUND", "intake-paper-role", "cause-unproven"
    if len(r.observed) != 1 or not r.observed <= CATEGORIES.keys():
        return "AMBIGUOUS_REPORT", "intake-paper-role", "cause-unproven"
    symptom, queue = CATEGORIES[next(iter(r.observed))]
    return symptom, queue, "cause-unproven"


def verify():
    def note(key, tags, bound=True, valid=True, independent=False):
        return Report(key, None if tags is None else frozenset(tags), bound, valid, independent)
    examples = (
        (note("r01", {"paper-link"}), "REPORTED_LINK", "link-review-role"),
        (note("r02", {"paper-motion"}, independent=True), "REPORTED_MOTION", "mechanism-review-role"),
        (note("r03", {"paper-surface"}), "REPORTED_SURFACE", "appearance-review-role"),
        (note("r04", {"paper-link", "paper-motion"}), "AMBIGUOUS_REPORT", "intake-paper-role"),
        (note("r05", {"paper-link"}, bound=False), "UNKNOWN_OR_UNBOUND", "intake-paper-role"),
        (note("r06", None), "UNKNOWN_OR_UNBOUND", "intake-paper-role"),
        (note("r07", {"not-in-mock-dictionary"}), "AMBIGUOUS_REPORT", "intake-paper-role"),
        (note("r08", {"paper-motion"}, valid=False), "UNKNOWN_OR_UNBOUND", "intake-paper-role"),
    )
    for report, expected, queue in examples:
        assert summarize(report) == (expected, queue, "cause-unproven")
    assert summarize(note("r09", ())) == summarize(note("r10", None))
    print("PASS: independently keyed anonymized synthetic reports, multiple/missing/identity/scope states, no causal assignment")
    print("No real tickets, customer details, classification, action, repairs or returns.")


if __name__ == "__main__":
    verify()
