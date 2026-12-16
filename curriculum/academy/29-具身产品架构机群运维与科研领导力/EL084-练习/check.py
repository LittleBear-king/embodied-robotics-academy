from itertools import combinations

NEED = {"identity", "reading", "witness"}
CARDS = {
    "docket": (2, {"identity", "reading"}),
    "copy": (1, {"identity", "reading"}),
    "independent": (3, {"witness"}),
    "identity": (1, {"identity"}),
    "reading": (2, {"reading"}),
    "summary": (1, set()),
}

def covers(available, *, require_original=True, budget=5):
    options = []
    for n in range(len(available)+1):
        for group in combinations(sorted(available), n):
            cost = sum(CARDS[key][0] for key in group)
            union = set().union(*(CARDS[key][1] for key in group))
            if cost <= budget and NEED <= union and (
                not require_original or "copy" not in group or "docket" in group
                or {"identity", "reading"} <= set(group)
            ):
                options.append((cost, group))
    return min(options) if options else None

cases = [
    (set(CARDS), {}, (5, ("docket", "independent"))),
    (set(CARDS), {"budget": 4}, None),
    (set(CARDS), {"budget": 4, "require_original": False}, (4, ("copy", "independent"))),
    ({"identity", "reading", "independent"}, {"budget": 6},
     (6, ("identity", "independent", "reading"))),
    ({"docket", "copy", "summary"}, {}, None),
    ({"identity", "independent", "summary"}, {}, None),
    ({"copy", "independent"}, {}, None),
    ({"docket", "independent"}, {}, (5, ("docket", "independent"))),
]
for i, (available, kwargs, expected) in enumerate(cases, 1):
    actual = covers(available, **kwargs)
    if actual != expected:
        raise RuntimeError((i, actual, expected))
    print(i, actual)
