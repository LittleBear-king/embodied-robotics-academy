"""Logical relation of fictional evidence cards, no protocol or device I/O."""

def decide(selected, boundary, policy, persistence, result):
    if (boundary not in ("held", "closed", "unknown") or policy not in ("strict", "carry")
            or not all(type(v) is bool for v in (selected, persistence, result))):
        raise ValueError("invalid classroom evidence")
    if not selected:
        return "selection-unverified"
    if boundary == "unknown":
        return "boundary-unverified"
    if boundary == "closed":
        if policy == "strict":
            return "not-continuous"
        if not persistence:
            return "persistence-missing"
    return "associated" if result else "result-unverified"
