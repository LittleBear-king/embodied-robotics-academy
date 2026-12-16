"""Completely fictional frozen exhibit cards; no graphics or simulation."""
from itertools import product

CELLS = ("left", "right", "rear")
LAYERS = {
    "L0": ("layout-a", ("blue", "green", "red")),
    "L1": ("layout-a", ("orange", "green", "purple")),
    "L2": ("layout-b", ("blue", "green", "red")),
}
RULES = {
    "P0": ("layout-a", (1, 1, 0), "truth1"),
    "P1": ("layout-a", (1, 0, 1), "truth1"),
    "P2": ("layout-b", (0, 1, 1), "truth1"),
}
VIEWS = {
    "O0": ("truth1", ("left", "right", "rear"), (1, 1, 1)),
    "O1": ("truth1", ("rear", "left", "right"), (1, 1, 1)),
    "O2": ("truth1", ("left", "right", "rear"), (1, 0, 1)),
    "O3": ("truth2", ("left", "right", "rear"), (1, 1, 1)),
}
NO_VALUE = "no-value"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pipeline(lid, pid, oid):
    layout, colors = LAYERS[lid]
    geometry, allowed, field = RULES[pid]
    source, order, valid = VIEWS[oid]
    need(layout == geometry and field == source, "contract")
    need(len(order) == len(CELLS) == len(valid) and set(order) == set(CELLS), "shape")
    truth = dict(zip(CELLS, allowed))
    return tuple(zip(CELLS, colors)), tuple(truth.items()), tuple(
        (cell, truth[cell] if marked else NO_VALUE) for cell, marked in zip(order, valid))


def independent(lid, pid, oid):
    if (lid == "L2") != (pid == "P2") or oid == "O3":
        raise ValueError("contract")
    palettes = {
        "L0": "blue green red", "L1": "orange green purple", "L2": "blue green red",
    }
    rule_sets = {"P0": {"left", "right"}, "P1": {"left", "rear"}, "P2": {"right", "rear"}}
    visual = tuple((cell, pal) for pal, cell in zip(palettes[lid].split(), CELLS))
    semantic = tuple((cell, int(cell in rule_sets[pid])) for cell in CELLS)
    view = []
    source_order = ("rear", "left", "right") if oid == "O1" else CELLS
    for c in source_order:
        view.append((c, NO_VALUE if oid == "O2" and c == "right" else int(c in rule_sets[pid])))
    return visual, semantic, tuple(view)


def compare(f, trio):
    try:
        return f(*trio)
    except ValueError:
        return None


def main():
    ok = 0
    for combo in product(LAYERS, RULES, VIEWS):
        result = compare(pipeline, combo)
        need(result == compare(independent, combo), "matrix mismatch")
        ok += result is not None
    base = pipeline("L0", "P0", "O0")
    visual = pipeline("L1", "P0", "O0")
    paper = pipeline("L0", "P1", "O0")
    order = pipeline("L0", "P0", "O1")
    absent = pipeline("L0", "P0", "O2")
    need(base[0] != visual[0] and base[1:] == visual[1:], "pure visual isolation")
    need(base[0] == paper[0] and base[1] != paper[1] and base[2] != paper[2], "rule change hidden by colors")
    need(base[1] == order[1] and base[2] != order[2] and dict(base[2]) == dict(order[2]), "order semantics")
    need(dict(absent[2])["right"] == NO_VALUE and dict(absent[1])["right"] == 1, "missing not false")
    need(compare(pipeline, ("L2","P0","O0")) is None and compare(pipeline, ("L0","P0","O3")) is None,
         "bad expected version")
    print("triples, eligible, rejected:", 36, ok, 36-ok)
    print("visual/rule/order/missing isolated:", 4)
    print("reference and missing reports:", base[2], absent[2])


if __name__ == "__main__":
    main()
