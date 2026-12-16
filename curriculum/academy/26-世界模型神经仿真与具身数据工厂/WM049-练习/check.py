"""Only fictional paper-contract fields; no physical dynamic simulation."""
from itertools import product

ASSETS = {
    "r0": ("frame-a", "ticks", "left-right", "g0", "blue"),
    "r1": ("frame-a", "ticks", "left-right", "g0", "green"),
    "r2": ("frame-a", "ticks", "left-right", "g1", "green"),
    "r3": ("frame-a", "ticks", "right-left", "g0", "blue"),
}
RULES = {
    "d0": ("frame-a", "ticks", "left-right", "g0", "rules-a"),
    "d1": ("frame-a", "ticks", "left-right", "g0", "rules-b"),
    "d2": ("frame-a", "ticks", "left-right", "g1", "rules-c"),
    "d3": ("frame-a", "marks", "left-right", "g0", "rules-a"),
}
G_EXPECTED = {
    "r0": {"d0", "d1"},
    "r1": {"d0", "d1"},
    "r2": {"d2"},
    "r3": set(),
}
V = (
    ("frame-a", "frame-b"), ("ticks", "marks"),
    ("left-right", "right-left"), ("g0", "g1"),
)
GRAPH = {
    "layout-a": (), "layout-b": (),
    "palette-a": (), "palette-b": (),
    "table-a": (), "table-b": (), "table-c": (),
    "r0": ("layout-a", "palette-a"), "r1": ("layout-a", "palette-b"),
    "r2": ("layout-b", "palette-b"), "r3": ("layout-a", "palette-a"),
    "d0": ("table-a",), "d1": ("table-b",), "d2": ("table-c",), "d3": ("table-a",),
    "c00": ("r0", "d0"), "c10": ("r1", "d0"), "c01": ("r0", "d1"),
    "c11": ("r1", "d1"), "c22": ("r2", "d2"), "report": ("c00", "c10", "c01", "c11"),
}


def demand(yes, why):
    if not yes:
        raise ValueError(why)


def compat(a, b):
    return a[:4] == b[:4]


def indexed_edges(assets, rules):
    """Bucket join through a graph of four-field prefix vertices."""
    root = {}
    for name, fields in rules.items():
        node = root
        for field in fields[:4]:
            node = node.setdefault(field, {})
        node.setdefault(None, set()).add(name)
    out = {}
    for name, fields in assets.items():
        node = root
        for field in fields[:4]:
            node = node.get(field, {})
        out[name] = node.get(None, set())
    return out


def ancestors(graph, target):
    active, done = set(), set()

    def walk(node):
        demand(node in graph, "orphan reference")
        demand(node not in active, "cycle")
        if node in done:
            return
        active.add(node)
        for p in graph[node]:
            walk(p)
        active.remove(node)
        done.add(node)

    walk(target)
    return done - {target}


def descendants(graph, leaf):
    reverse = {k: set() for k in graph}
    for child, parents in graph.items():
        for parent in parents:
            demand(parent in reverse, "orphan reference")
            reverse[parent].add(child)
    return ancestors(reverse, leaf)


def rejected(run):
    try:
        run()
    except ValueError:
        return
    raise RuntimeError("negative accepted")


def main():
    matrix = {k: {j for j, b in RULES.items() if compat(a, b)} for k, a in ASSETS.items()}
    demand(matrix == indexed_edges(ASSETS, RULES) == G_EXPECTED, "fixture matrix")
    attrs = {str(i): (*x, "metadata") for i, x in enumerate(product(*V))}
    wide = indexed_edges(attrs, attrs)
    checks = 0
    for k, a in attrs.items():
        for j, b in attrs.items():
            demand(compat(a, b) == (j in wide[k]), "graph vs equality")
            checks += 1
    reach = 0
    for x in GRAPH:
        for y in GRAPH:
            demand((x in ancestors(GRAPH, y)) == (y in descendants(GRAPH, x)), "reverse closure")
            reach += 1
    demand(descendants(GRAPH, "palette-a") == {"r0", "r3", "c00", "c01", "report"}, "known palette scope")
    demand(descendants(GRAPH, "table-a") == {"d0", "d3", "c00", "c10", "report"}, "known table scope")
    rejected(lambda: ancestors({**GRAPH, "c10": ("r1", "missing")}, "report"))
    rejected(lambda: ancestors({**GRAPH, "table-a": ("report",)}, "report"))
    demand(not compat(ASSETS["r3"], RULES["d0"]), "reversed semantic order")
    demand(not compat(ASSETS["r0"], RULES["d3"]), "unit mismatch")
    print("eligible pairs", [(a, b) for a in sorted(matrix) for b in sorted(matrix[a])])
    print("matrix/grid and closure comparisons", checks, reach)
    print("negative controls", 4)


if __name__ == "__main__":
    main()
