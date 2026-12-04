"""Fictional ownership-audit worksheet, no resources or external actions."""
NAMES = "ABC"


def audit(run, coverage, rows):
    if not coverage <= set(NAMES):
        raise ValueError("unknown classroom coverage")
    active, contradictions = set(), []
    for scope, name, op in rows:
        if scope != run:
            continue
        if name not in tuple(NAMES) or op not in ("+", "-"):
            raise ValueError("invalid paper record")
        if op == "+" and name not in active:
            active.add(name)
        elif op == "-" and name in active:
            active.remove(name)
        else:
            contradictions.append(name)
    result = ("history-contradiction" if contradictions else "residual" if active else
              "closed" if coverage == set(NAMES) else "coverage-missing")
    return result, tuple(name for name in NAMES if name in active), tuple(contradictions)
