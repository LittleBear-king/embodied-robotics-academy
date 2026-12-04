from itertools import product

ROLES = {"in": "edge-in", "out": "edge-out"}

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def virtual(log):
    order = "PQCU"
    found, refused = "", []
    for i, kind in enumerate(log):
        if len(found) == len(order) or kind != order[len(found)]:
            refused.append(i)
        else:
            found += kind
    return found == order, tuple(refused)

def bounds(start, end, deadline):
    low, high = end[0] - start[1], end[1] - start[0]
    if high < 0:
        return "ORDER-CONFLICT", (low, high)
    if low < 0:
        return "ORDER-UNCERTAIN", (low, high)
    return ("ON-TIME" if high <= deadline else "LATE" if low > deadline else "WINDOW-UNCERTAIN"), (low, high)

def audit(rows, deadline):
    good, rejected, conflicts = {}, [], set()
    for i, (origin, generation, identity, role, point, span) in enumerate(rows):
        if (origin != "paper-independent" or generation != "two" or identity != "A"
            or role not in ROLES or point != ROLES[role] or span[0] > span[1]):
            rejected.append(i)
        elif role in good:
            rejected.append(i)
            if good[role] != span:
                conflicts.add(role)
        else:
            good[role] = span
    if conflicts:
        return "CONFLICT", None, tuple(rejected)
    if set(good) != set(ROLES):
        return "MISSING", None, tuple(rejected)
    return (*bounds(good["in"], good["out"], deadline), tuple(rejected))

def row(role, span, gen="two", src="paper-independent", point=None):
    return src, gen, "A", role, ROLES[role] if point is None else point, span

def oracle(a, b, threshold):
    values = {y-x for x in range(a[0], a[1]+1) for y in range(b[0], b[1]+1)}
    if all(v < 0 for v in values):
        label = "ORDER-CONFLICT"
    elif any(v < 0 for v in values):
        label = "ORDER-UNCERTAIN"
    else:
        passing = {v <= threshold for v in values}
        label = {frozenset({True}): "ON-TIME", frozenset({False}): "LATE",
                 frozenset({False, True}): "WINDOW-UNCERTAIN"}[frozenset(passing)]
    return label, (min(values), max(values))

def main():
    x, y = row("in", (9, 11)), row("out", (13, 15))
    checks = (
        virtual("PQCU") == (True, ()),
        virtual("PQUC") == (False, (2,)),
        virtual("PQUCU") == (True, (2,)),
        audit((x, y), 5) == ("WINDOW-UNCERTAIN", (2, 6), ()),
        audit((x, y), 6) == ("ON-TIME", (2, 6), ()),
        audit((x, y), 1) == ("LATE", (2, 6), ()),
        audit((x, row("out", (13, 15), src="virtual")), 5) == ("MISSING", None, (1,)),
        audit((x, row("out", (13, 15), gen="one")), 5) == ("MISSING", None, (1,)),
        audit((x, row("out", (13, 15), point="reader")), 5) == ("MISSING", None, (1,)),
        audit((x, y, row("out", (14, 16))), 5) == ("CONFLICT", None, (2,)),
        audit((x, row("out", (8, 10))), 5) == ("ORDER-UNCERTAIN", (-3, 1), ()),
        audit((x, row("out", (3, 6))), 5) == ("ORDER-CONFLICT", (-8, -3), ()),
        audit((x, y, y), 5) == ("WINDOW-UNCERTAIN", (2, 6), (2,)),
    )
    need(all(checks), "fixed contrasts")
    spans = [(lo, hi) for lo in range(6) for hi in range(lo, 6)]
    n = 0
    for a, b, deadline in product(spans, spans, range(6)):
        need(bounds(a, b, deadline) == oracle(a, b, deadline), (a,b,deadline))
        n += 1
    print("same virtual completion: missing independent pair versus hypothetical age 2..6")
    print("deadline 5 uncertain; 6 guaranteed; 1 late; overlap cannot certify order")
    print(f"13 fixed checks; {n} independent integer interval comparisons; synthetic only")

if __name__ == "__main__":
    main()
