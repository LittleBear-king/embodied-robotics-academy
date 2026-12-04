"""A fixed paper-clock exercise. Does not access devices or clocks."""

STAGES = ("submit", "accept", "ready", "read")


def order(left, right):
    if left[1] < right[0]:
        return "before"
    if left[0] >= right[1]:
        return "excluded"
    return "uncertain"


def assess(run, cards):
    groups = {stage: set() for stage in STAGES}
    for scope, stage, start, end in cards:
        if scope != run:
            continue
        if stage not in groups or not 0 <= start <= end:
            raise ValueError("invalid paper card")
        groups[stage].add((start, end))

    def edge(left, right):
        if len(left) > 1 or len(right) > 1:
            return "conflict"
        if not left or not right:
            return "missing"
        return order(next(iter(left)), next(iter(right)))

    details = tuple(edge(groups[a], groups[b]) for a, b in zip(STAGES, STAGES[1:]))
    result = ("contradicted" if "excluded" in details else
              "supported" if all(x == "before" for x in details) else "unresolved")
    return result, details
