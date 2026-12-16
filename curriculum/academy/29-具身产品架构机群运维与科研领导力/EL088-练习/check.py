from dataclasses import dataclass

@dataclass(frozen=True)
class Evidence:
    drafts: frozenset
    checked: frozenset
    accepted: frozenset
    accountable: frozenset

CURRENT = "paper-v2"
BASE = Evidence(frozenset({"reader", "scribe"}), frozenset({"reader", "scribe"}),
                frozenset({("reader", CURRENT), ("scribe", "paper-v1")}),
                frozenset({"reader", "scribe"}))

def readiness(record, version):
    final = {role for role, seen_version in record.accepted if seen_version == version}
    return record.drafts & record.checked & final & record.accountable

def permitted(allowed_a, allowed_b, request, *, source_bound, lineage_complete):
    return source_bound and lineage_complete and request in (allowed_a & allowed_b)

A = {("classroom", "read"), ("outside", "read")}
B = {("classroom", "read"), ("classroom", "copy")}

facts = [
    (readiness(BASE, CURRENT), {"reader"}),
    (readiness(BASE, "paper-v1"), {"scribe"}),
    (readiness(Evidence(BASE.drafts, BASE.checked, BASE.accepted, frozenset()), CURRENT), set()),
    (permitted(A, B, ("classroom", "read"), source_bound=True, lineage_complete=True), True),
    (permitted(A, B, ("outside", "read"), source_bound=True, lineage_complete=True), False),
    (permitted(A, B, ("classroom", "copy"), source_bound=True, lineage_complete=True), False),
    (permitted(A, B, ("classroom", "read"), source_bound=False, lineage_complete=True), False),
    (permitted(A, B, ("classroom", "read"), source_bound=True, lineage_complete=False), False),
]
for idx, (actual, expected) in enumerate(facts, 1):
    if actual != expected:
        raise RuntimeError((idx, actual, expected))
    print(idx, ",".join(sorted(actual)) if isinstance(actual, (set, frozenset)) else actual)
