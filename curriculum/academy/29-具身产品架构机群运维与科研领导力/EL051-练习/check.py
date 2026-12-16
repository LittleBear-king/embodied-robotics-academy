REGISTRY = {
    "sheet-A": ("page", 0, 4),
    "sheet-B": ("page", 4, 9),
    "tab-A": ("part", 0, 4),
    "sheet-C": ("page", 2, 9),
}
ALIASES = (
    ("west", "sheet-A", 0, 4),
    ("west", "sheet-B", 4, 9),
    ("reed", "sheet-A", 2, 4),
    ("reed", "sheet-C", 2, 9),
    ("strip", "tab-A", 0, 4),
)

def resolve(label, t, kind="page"):
    matches = {
        key for name, key, start, stop in ALIASES
        if name == label and start <= t < stop
        and REGISTRY[key][0] == kind and REGISTRY[key][1] <= t < REGISTRY[key][2]
    }
    if len(matches) == 1:
        return matches.pop()
    return "ambiguous" if matches else "unmatched"

def targets(t, kind="page"):
    return sorted(k for k, (obj_kind, start, stop) in REGISTRY.items()
                  if obj_kind == kind and start <= t < stop)

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

check("west-before", resolve("west", 3), "sheet-A")
check("west-boundary", resolve("west", 4), "sheet-B")
check("overlap-name", resolve("reed", 3), "ambiguous")
check("era-clears", resolve("reed", 5), "sheet-C")
check("wrong-kind", resolve("strip", 3), "unmatched")
check("part-kind", resolve("strip", 3, "part"), "tab-A")
check("expired", resolve("west", 9), "unmatched")
check("never-registered", resolve("unknown", 3), "unmatched")
check("targets-at-3", targets(3), ["sheet-A", "sheet-C"])
check("targets-at-4", targets(4), ["sheet-B", "sheet-C"])
