OLD = "red"
GRAPH = {"guide": ("index",), "index": ("red",), "red": (), "blue": (), "archive": ("red",)}
NEW = dict(GRAPH, index=("blue",))
LIVE = ("guide",)

def reachable(edges, roots):
    if any(target not in edges for targets in edges.values() for target in targets):
        raise ValueError("invalid edge")
    pending = list(roots)
    seen = set()
    while pending:
        key = pending.pop()
        if key not in seen:
            seen.add(key)
            pending.extend(edges[key])
    return seen

def classify(edges, roots=LIVE, *, verified=True, archive_saved=True):
    if not verified:
        return "coverage-open"
    if OLD in reachable(edges, roots):
        return "retain-live"
    if not archive_saved:
        return "archive-open"
    return "omit-live"

cases = [
    (GRAPH, LIVE, {}, "retain-live"),
    (NEW, LIVE, {}, "omit-live"),
    (NEW, ("guide", "archive"), {}, "retain-live"),
    (NEW, LIVE, {"verified": False}, "coverage-open"),
    (NEW, LIVE, {"archive_saved": False}, "archive-open"),
    (dict(NEW, blue=("index",)), LIVE, {}, "omit-live"),
    (dict(NEW, blue=("guide", "red")), LIVE, {}, "retain-live"),
]
for i, (edges, roots, kwargs, expected) in enumerate(cases, 1):
    got = classify(edges, roots, **kwargs)
    if got != expected:
        raise RuntimeError((i, got, expected))
    print(i, got)
for use in range(5):
    retained = 3 * use
    changed = 8 + use
    sign = ("retain" if retained < changed else
            "change" if changed < retained else "tie")
    if sign != ("retain" if use < 4 else "tie"):
        raise RuntimeError(use)
    print("paper-cost", use, retained, changed, sign)
if not (3*5 > 8+5):
    raise RuntimeError("break-even")
print("five reads: change")
