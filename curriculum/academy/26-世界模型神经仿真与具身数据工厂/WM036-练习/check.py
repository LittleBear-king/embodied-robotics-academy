"""Fictional paper exhibit: no physical materials or equipment."""
from itertools import product

UNKNOWN = "UNKNOWN"
BASE = {"arch": ("top", "side"), "drum": ("top", "side")}
NODES = {
    "left": {"asset": "arch", "local": {"top": "ink"}, "instance": "ash"},
    "right": {"asset": "arch", "local": {}, "instance": None},
    "back": {"asset": "drum", "local": {"side": "gold"}, "instance": None},
}
GLOBAL = {"arch": "paper", "drum": None}


def demand(p, msg):
    if not p:
        raise ValueError(msg)


def tree(base, nodes, global_defaults):
    out = {}
    for node, settings in nodes.items():
        asset = settings["asset"]
        demand(asset in base, "orphan prototype")
        local = settings["local"]
        demand(set(local) <= set(base[asset]), "orphan local face")
        demand(len(set(base[asset])) == len(base[asset]), "ambiguous prototype face")
        for face in base[asset]:
            if face in local:
                value, src = local[face], "face"
            elif settings["instance"] is not None:
                value, src = settings["instance"], "instance"
            elif global_defaults.get(asset) is not None:
                value, src = global_defaults[asset], "global"
            else:
                value, src = UNKNOWN, "missing"
            demand(value is not None, "null local record")
            out[node, asset, face] = value, src
    return out


def flatten(base, nodes, global_defaults):
    tbl = []
    rows = []
    for n, settings in nodes.items():
        a = settings["asset"]
        for f in base[a]:
            rows.append((n, a, f))
        tbl.extend((3, (n, a, f), v, "face") for f, v in settings["local"].items())
        if settings["instance"] is not None:
            tbl.append((2, (n, a), settings["instance"], "instance"))
    tbl.extend((1, (a,), v, "global") for a, v in global_defaults.items() if v is not None)
    answer = {}
    for n, a, f in rows:
        allowed = {(n, a, f), (n, a), (a,)}
        best = [(0, (), UNKNOWN, "missing")]
        for item in tbl:
            if item[1] in allowed:
                if item[0] > best[0][0]:
                    best = [item]
                elif item[0] == best[0][0]:
                    best.append(item)
        distinct = {(v, s) for _, _, v, s in best}
        demand(len(distinct) == 1, "conflicting labels")
        answer[n, a, f] = distinct.pop()
    return answer


def feed_flat(rows, entries):
    """Raw flat tier validation before dictionary storage."""
    result = {}
    for key in rows:
        usable = [(p, v) for selector, p, v in entries if selector == key]
        if not usable:
            result[key] = UNKNOWN
        else:
            top = max(p for p, _ in usable)
            values = {v for p, v in usable if p == top}
            demand(len(values) == 1, "conflicting same tier")
            result[key] = values.pop()
    return result


def rejects(f):
    try:
        f()
    except ValueError:
        return
    raise RuntimeError("negative not rejected")


def main():
    found = tree(BASE, NODES, GLOBAL)
    demand(found == flatten(BASE, NODES, GLOBAL), "original mismatch")
    demand(found["left", "arch", "top"] == ("ink", "face"), "local")
    demand(found["left", "arch", "side"] == ("ash", "instance"), "instance")
    demand(found["right", "arch", "top"] == ("paper", "global"), "leakage")
    demand(found["back", "drum", "top"] == ("UNKNOWN", "missing"), "unknown collapsed")
    n = 0
    for a, b, c, d, g in product((None, "amber", "silver"), repeat=5):
        nodes = {
            "west": {"asset": "arch", "local": {} if a is None else {"top": a}, "instance": b},
            "east": {"asset": "arch", "local": {} if c is None else {"top": c}, "instance": d},
        }
        defaults = {"arch": g}
        one, two = tree(BASE, nodes, defaults), flatten(BASE, nodes, defaults)
        demand(one == two, "grid mismatch")
        n += len(one)
    swapped = {**NODES, "left": {**NODES["left"], "local": {"side": "ink"}}}
    wrong = tree(BASE, swapped, GLOBAL)
    demand(found.keys() == wrong.keys() and found != wrong, "geometry does not witness labels")
    orphan = {**NODES, "left": {**NODES["left"], "local": {"lost": "ink"}}}
    rejects(lambda: tree(BASE, orphan, GLOBAL))
    rejects(lambda: tree({**BASE, "arch": ("top", "top")}, NODES, GLOBAL))
    rejects(lambda: feed_flat(["r"], [("r", 2, "ink"), ("r", 2, "gold")]))
    demand(feed_flat(["r"], [("r", 2, "ink"), ("r", 2, "ink")]) == {"r": "ink"}, "exact copy")
    print("original assignments:", sorted(found.items()))
    print("tree vs flat grid face comparisons:", n)
    print("orphan, ambiguous geometry, tier conflict and wrong-face controls: 4")


if __name__ == "__main__":
    main()
